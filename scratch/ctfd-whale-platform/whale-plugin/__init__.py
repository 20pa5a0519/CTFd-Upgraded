from __future__ import division

import json
import random
import uuid
import threading
from datetime import datetime

from flask import Blueprint, render_template, request
from flask_apscheduler import APScheduler

from CTFd.plugins import register_plugin_assets_directory, register_admin_plugin_menu_bar
from CTFd.plugins.challenges import CHALLENGE_CLASSES
from CTFd.utils import user as current_user
from CTFd.utils.decorators import admins_only, authed_only
from .control_utils import ControlUtil
from .db_utils import DBUtils
from .redis_utils import RedisUtils
from .models import DynamicDockerChallenge, DynamicValueDockerChallenge


_lock = threading.Lock()
_scheduler_started = False


def load(app):
    app.db.create_all()
    CHALLENGE_CLASSES["dynamic_docker"] = DynamicValueDockerChallenge
    register_plugin_assets_directory(
        app, base_path="/plugins/ctfd-whale/assets/"
    )
    register_admin_plugin_menu_bar(
        title="Whale",
        route="/plugins/ctfd-whale/admin/settings"
    )

    page_blueprint = Blueprint(
        "ctfd-whale",
        __name__,
        template_folder="templates",
        static_folder="assets",
        url_prefix="/plugins/ctfd-whale"
    )
    import os
    import jinja2
    plugin_dir = os.path.dirname(os.path.abspath(__file__))
    plugin_template_dir = os.path.join(plugin_dir, 'templates')

    def render_plugin_template(template_name, **kwargs):
        """Render a template from the plugin's own template directory,
        falling back to CTFd's admin theme for base templates."""
        # Create a loader that checks plugin templates first, then CTFd themes
        loader = jinja2.ChoiceLoader([
            jinja2.FileSystemLoader(plugin_template_dir),
            app.jinja_loader,
        ])
        env = jinja2.Environment(loader=loader)
        # Copy Flask/CTFd template globals (url_for, etc.)
        env.globals.update(app.jinja_env.globals)
        template = env.get_template(template_name)
        return template.render(**kwargs)

    @page_blueprint.route('/admin/settings', methods=['GET'])
    @admins_only
    def admin_list_configs():
        configs = DBUtils.get_all_configs()
        return render_plugin_template('whale_config.html', configs=configs)

    @page_blueprint.route('/admin/settings', methods=['PATCH'])
    @admins_only
    def admin_save_configs():
        req = request.get_json()
        DBUtils.save_all_configs(req.items())
        redis_util = RedisUtils(app=app)
        redis_util.init_redis_port_sets()
        return json.dumps({'success': True})

    @page_blueprint.route('/admin/images', methods=['GET'])
    @admins_only
    def admin_list_images():
        """List Docker images available on the host for challenge creation."""
        try:
            import docker as docker_lib
            configs = DBUtils.get_all_configs()
            client = docker_lib.DockerClient(
                base_url=configs.get("docker_api_url", "unix:///var/run/docker.sock")
            )
            images = client.images.list()
            result = []
            for img in images:
                for tag in img.tags:
                    result.append({
                        'id': img.short_id,
                        'tag': tag,
                        'size': round(img.attrs.get('Size', 0) / (1024 * 1024), 1),
                    })
            result.sort(key=lambda x: x['tag'])
            return json.dumps({'success': True, 'data': result})
        except Exception as e:
            return json.dumps({'success': False, 'msg': str(e)})


    @page_blueprint.route("/admin/containers", methods=['GET'])
    @admins_only
    def admin_list_containers():
        configs = DBUtils.get_all_configs()
        page = abs(request.args.get("page", 1, type=int))
        results_per_page = 50
        page_start = results_per_page * (page - 1)
        page_end = results_per_page * (page - 1) + results_per_page

        count = DBUtils.get_all_alive_container_count()
        containers = DBUtils.get_all_alive_container_page(page_start, page_end)

        pages = int(count / results_per_page) + (count % results_per_page > 0)
        return render_plugin_template("whale_containers.html", containers=containers, pages=pages, curr_page=page,
                               curr_page_start=page_start, configs=configs)

    @page_blueprint.route("/admin/containers", methods=['DELETE'])
    @admins_only
    def admin_delete_container():
        user_id = request.args.get('user_id')
        ControlUtil.remove_container(app, user_id)
        return json.dumps({'success': True})

    @page_blueprint.route("/admin/containers", methods=['PATCH'])
    @admins_only
    def admin_renew_container():
        user_id = request.args.get('user_id')
        challenge_id = request.args.get('challenge_id')
        DBUtils.renew_current_container(user_id=user_id, challenge_id=challenge_id)
        return json.dumps({'success': True})

    @page_blueprint.route('/container', methods=['POST'])
    @authed_only
    def add_container():
        user_id = current_user.get_current_user().id
        redis_util = RedisUtils(app=app, user_id=user_id)

        if not redis_util.acquire_lock():
            return json.dumps({'success': False, 'msg': 'Request Too Fast!'})

        if ControlUtil.frequency_limit():
            redis_util.release_lock()
            return json.dumps({'success': False, 'msg': 'Frequency limit, You should wait at least 1 min.'})

        try:
            ControlUtil.remove_container(app, user_id)
            challenge_id = request.args.get('challenge_id')
            ControlUtil.check_challenge(challenge_id, user_id)

            configs = DBUtils.get_all_configs()
            current_count = DBUtils.get_all_alive_container_count()
            if int(configs.get("docker_max_container_count", "100")) <= int(current_count):
                redis_util.release_lock()
                return json.dumps({'success': False, 'msg': 'Max container count exceed.'})

            dynamic_docker_challenge = DynamicDockerChallenge.query \
                .filter(DynamicDockerChallenge.id == challenge_id) \
                .first_or_404()
            flag = "flag{" + str(uuid.uuid4()) + "}"

            # Always use direct port mapping (no frp needed)
            port = redis_util.get_available_port()
            ControlUtil.add_container(app=app, user_id=user_id, challenge_id=challenge_id, flag=flag, port=port)

            redis_util.release_lock()
            return json.dumps({'success': True})
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"[CTFd Whale] Error in add_container: {e}")
            try:
                redis_util.release_lock()
            except Exception:
                pass
            return json.dumps({'success': False, 'msg': f'Error creating instance: {str(e)}'})

    @page_blueprint.route('/container', methods=['GET'])
    @authed_only
    def list_container():
        try:
            user_id = current_user.get_current_user().id
            challenge_id = request.args.get('challenge_id')
            ControlUtil.check_challenge(challenge_id, user_id)
            data = ControlUtil.get_container(user_id=user_id)
            configs = DBUtils.get_all_configs()
            timeout = int(configs.get("docker_timeout", "3600") or "3600")
            if data is not None:
                if int(data.challenge_id) != int(challenge_id):
                    return json.dumps({})
                dynamic_docker_challenge = DynamicDockerChallenge.query \
                    .filter(DynamicDockerChallenge.id == data.challenge_id) \
                    .first_or_404()

                host_ip = configs.get('frp_direct_ip_address', 'localhost')
                remaining = timeout - (datetime.now() - data.start_time).seconds

                return json.dumps({
                    'success': True,
                    'type': 'redirect',
                    'ip': host_ip,
                    'port': data.port,
                    'remaining_time': remaining,
                    'lan_domain': str(user_id) + "-" + data.uuid
                })
            else:
                return json.dumps({'success': True})
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"[CTFd Whale] Error in list_container: {e}")
            return json.dumps({'success': True})

    @page_blueprint.route('/container', methods=['DELETE'])
    @authed_only
    def remove_container():
        user_id = current_user.get_current_user().id
        redis_util = RedisUtils(app=app, user_id=user_id)
        if not redis_util.acquire_lock():
            return json.dumps({'success': False, 'msg': 'Request Too Fast!'})

        if ControlUtil.frequency_limit():
            return json.dumps({'success': False, 'msg': 'Frequency limit, You should wait at least 1 min.'})

        if ControlUtil.remove_container(app, user_id):
            redis_util.release_lock()
            return json.dumps({'success': True})
        else:
            return json.dumps({'success': False, 'msg': 'Failed when destroy instance, please contact admin!'})

    @page_blueprint.route('/container', methods=['PATCH'])
    @authed_only
    def renew_container():
        user_id = current_user.get_current_user().id
        redis_util = RedisUtils(app=app, user_id=user_id)
        if not redis_util.acquire_lock():
            return json.dumps({'success': False, 'msg': 'Request Too Fast!'})

        if ControlUtil.frequency_limit():
            return json.dumps({'success': False, 'msg': 'Frequency limit, You should wait at least 1 min.'})

        configs = DBUtils.get_all_configs()
        challenge_id = request.args.get('challenge_id')
        ControlUtil.check_challenge(challenge_id, user_id)
        docker_max_renew_count = int(configs.get("docker_max_renew_count", "5"))
        container = ControlUtil.get_container(user_id)
        if container is None:
            return json.dumps({'success': False, 'msg': 'Instance not found.'})
        if container.renew_count >= docker_max_renew_count:
            return json.dumps({'success': False, 'msg': 'Max renewal times exceed.'})
        ControlUtil.renew_container(user_id=user_id, challenge_id=challenge_id)
        redis_util.release_lock()
        return json.dumps({'success': True})

    def auto_clean_container():
        with app.app_context():
            results = DBUtils.get_all_expired_container()
            for r in results:
                ControlUtil.remove_container(app, r.user_id)

    app.register_blueprint(page_blueprint)

    global _scheduler_started
    with _lock:
        if not _scheduler_started:
            try:
                scheduler = APScheduler()
                scheduler.init_app(app)
                scheduler.start()
                scheduler.add_job(id='whale-auto-clean', func=auto_clean_container, trigger="interval", seconds=10)
                _scheduler_started = True

                redis_util = RedisUtils(app=app)
                redis_util.init_redis_port_sets()

                print("[CTFd Whale] Started successfully")
            except Exception as e:
                print(f"[CTFd Whale] Scheduler error: {e}")
