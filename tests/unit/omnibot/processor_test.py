from copy import deepcopy

import pytest

from omnibot import processor
from omnibot.services.slack.interactive_component import InteractiveComponent
from omnibot.services.slack.message import Message


@pytest.mark.parametrize(
    "forward_flags",
    [[True, False, True], [False, True, False], [None, "true", 1]],
)
@pytest.mark.parametrize("matched", [False, True])
@pytest.mark.parametrize("headers", [None, {"X-Existing": "keep"}])
def test_action_token_header_is_isolated_to_each_handler(
    forward_flags,
    matched,
    headers,
    mocker,
):
    log = mocker.patch.object(processor.logger, "info")
    mocker.patch("omnibot.services.slack.get_user", return_value={})
    mocker.patch("omnibot.services.slack.get_channel", return_value={})
    mocker.patch.object(Message, "_parse_payload")
    http = mocker.patch(
        "omnibot.callbacks.network_callbacks._get_requests_session",
    ).return_value
    http.post.return_value.status_code = 200
    http.post.return_value.json.return_value = {}
    callback = {
        "module": "omnibot.callbacks.network_callbacks:http_callback",
        "kwargs": {
            "request_kwargs": {
                "url": "https://example.com/callback",
                "headers": headers,
            },
        },
    }
    bot = mocker.Mock()
    bot.message_handlers = [
        {
            "match": "test" if matched else "does-not-match",
            "match_type": "regex",
            "forward_action_token": flag,
            "callbacks": [callback, callback],
        }
        for flag in forward_flags
    ]
    original_handlers = deepcopy(bot.message_handlers)
    mocker.patch.object(processor.settings, "HELP_CALLBACK", {"callback": callback})
    event = {
        "type": "app_mention",
        "text": "test",
        "ts": "1234567.000001",
        "channel": "C123456AB",
    }
    message = Message(bot, event, {})
    message._payload["directed"] = True
    expected_flags = (
        [flag for flag in forward_flags for _ in range(2)] if matched else [False]
    )
    for token in ("synthetic-action-token", "next-synthetic-action-token", None):
        if token:
            event["action_token"] = token
        else:
            event.pop("action_token", None)
        original_event = deepcopy(event)
        http.post.reset_mock()

        processor._process_message_message_handlers(message)

        assert http.post.call_count == len(expected_flags)
        for call, flag in zip(http.post.call_args_list, expected_flags):
            expected_headers = headers
            if flag is True and token:
                expected_headers = {**(headers or {}), "X-Slack-Action-Token": token}
            assert call.kwargs["headers"] == expected_headers
            assert "action_token" not in call.kwargs["json"]
        assert not hasattr(message, "action_token")
        assert "action_token" not in message.payload
        assert event == original_event
        assert bot.message_handlers == original_handlers
    assert "synthetic-action-token" not in repr(log.call_args_list)


@pytest.mark.parametrize(
    "component,slack_channel,expected",
    [
        (
            {"channel": {"id": "C1", "name": "general"}, "message": {"ts": "1.0"}},
            {"id": "C1", "is_channel": True},
            {"channel": "C1", "thread_ts": "1.0"},
        ),
        (
            {"channel": {"id": "C1", "name": "general"}, "message_ts": "2.0"},
            {"id": "C1", "is_channel": True},
            {"channel": "C1", "thread_ts": "2.0"},
        ),
        (
            {"channel": {"id": "D1", "name": "directmessage"}, "message_ts": "2.0"},
            {"id": "D1", "is_im": True},
            {"channel": "D1"},
        ),
        # Views and global shortcuts have neither a channel nor a message
        ({"kwargs": {"channel": "pong"}}, {}, {"channel": "pong"}),
    ],
)
def test_interactive_component_post_message_default_thread(
    component,
    slack_channel,
    expected,
    mocker,
):
    mocker.patch("omnibot.services.slack.get_channel", return_value=slack_channel)
    client = mocker.patch("omnibot.services.slack.client").return_value
    client.api_call.return_value = {"ok": True}
    kwargs = {"text": "hi", **component.pop("kwargs", {})}
    component = InteractiveComponent(
        mocker.Mock(),
        {"type": "message_action", "callback_id": "test", **component},
        {},
    )
    mocker.patch.object(
        processor,
        "_handle_callback",
        return_value={"actions": [{"action": "chat.postMessage", "kwargs": kwargs}]},
    )

    processor._handle_interactive_component_callback(component, {}, "ephemeral")

    client.api_call.assert_called_once_with("chat.postMessage", text="hi", **expected)
