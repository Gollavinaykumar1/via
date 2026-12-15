from backend.core.action_policy import detect_external_actions


def test_plain_build_does_not_authorize_external_actions():
    actions = detect_external_actions("Create an inventory management web application")

    assert actions == {
        "push_to_github": False,
        "deploy_to_render": False,
        "deployment_requested": False,
    }


def test_explicit_github_publish_authorizes_only_github_push():
    actions = detect_external_actions("Build the app and push it to GitHub")

    assert actions["push_to_github"] is True
    assert actions["deploy_to_render"] is False


def test_explicit_render_deployment_requires_github_publish_first():
    actions = detect_external_actions("Build the app and deploy it to Render")

    assert actions["push_to_github"] is True
    assert actions["deploy_to_render"] is True
    assert actions["deployment_requested"] is True


def test_other_cloud_provider_is_not_silently_mapped_to_render():
    actions = detect_external_actions("Deploy this app to AWS")

    assert actions["push_to_github"] is False
    assert actions["deploy_to_render"] is False
    assert actions["deployment_requested"] is True


def test_deployment_as_a_feature_name_is_not_a_deploy_instruction():
    actions = detect_external_actions("Create a deployment monitoring dashboard")

    assert actions["deployment_requested"] is False


def test_publish_online_without_provider_does_not_start_deployment():
    actions = detect_external_actions("Publish this website online")

    assert actions["deployment_requested"] is True
    assert actions["push_to_github"] is False
    assert actions["deploy_to_render"] is False


def test_launch_my_website_is_recognized_as_deployment_intent():
    actions = detect_external_actions("Launch my website")

    assert actions["deployment_requested"] is True
    assert actions["deploy_to_render"] is False
