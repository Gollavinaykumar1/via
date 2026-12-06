from backend.main import DeployRequest


def test_deploy_endpoint_defaults_to_no_external_side_effects():
    request = DeployRequest(task="Build a sample inventory application")

    assert request.push_to_github is False
    assert request.deploy_to_render is False


def test_deploy_endpoint_allows_explicit_external_action_opt_in():
    request = DeployRequest(
        task="Build a sample inventory application",
        push_to_github=True,
        deploy_to_render=True,
    )

    assert request.push_to_github is True
    assert request.deploy_to_render is True
