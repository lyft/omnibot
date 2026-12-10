import copy

import pytest

from omnibot.services.slack.bot import Bot
from omnibot.services.slack.message import Message
from omnibot.services.slack.message import MessageUnsupportedError
from omnibot.services.slack.team import Team


def test_message(mocker):
    _team = Team.get_team_by_name("testteam")
    _bot = Bot.get_bot_by_name(_team, "echobot")
    _bot._bot_data["user_id"] = "A12345678"
    event = {
        "ts": "1234567.12",
        "thread_ts": None,
        "user": "A12345678",
        "text": "<@A12345678> echo I am <!here|here> in <#C123456AB|channel-channel>. See: <http://example.com> :simple_smile:",  # noqa:E501
        "channel": "C123456AB",
    }
    event_trace = {
        "event_ts": "1234567.12",
        "event_type": "message",
        "app_id": _bot.bot_id,
        "team_id": _bot.team.team_id,
        "bot_receiver": _bot.name,
    }
    get_user_mock = mocker.patch("omnibot.services.slack.get_user")
    user_ret = {"A12345678": {}}
    get_user_mock.return_value = user_ret
    get_channel_mock = mocker.patch("omnibot.services.slack.get_channel")
    channel_ret = {"C123456AB": {}}
    get_channel_mock.return_value = channel_ret
    extract_users_mock = mocker.patch("omnibot.services.slack.parser.extract_users")
    user_ret = {"<@A12345678>": "echobot"}
    extract_users_mock.return_value = user_ret
    replace_users_mock = mocker.patch("omnibot.services.slack.parser.replace_users")
    replace_users_mock.return_value = "@echobot echo I am <!here|here> in <#C123456AB|channel-channel>. See: <http://example.com> :simple_smile:"  # noqa:E501
    extract_channels_mock = mocker.patch(
        "omnibot.services.slack.parser.extract_channels",
    )
    channels_ret = {"<#C123456AB|channel-channel>": "channel-channel"}
    extract_channels_mock.return_value = channels_ret
    replace_channels_mock = mocker.patch(
        "omnibot.services.slack.parser.replace_channels",
    )
    replace_channels_mock.return_value = "@echobot echo I am <!here|here> in #channel-channel. See: <http://example.com> :simple_smile:"  # noqa:E501
    extract_subteams_mock = mocker.patch(
        "omnibot.services.slack.parser.extract_subteams",
    )
    extract_subteams_mock.return_value = {}
    extract_specials_mock = mocker.patch(
        "omnibot.services.slack.parser.extract_specials",
    )
    special_ret = {"<!here|here>": "@here"}
    extract_specials_mock.return_value = special_ret
    replace_specials_mock = mocker.patch(
        "omnibot.services.slack.parser.replace_specials",
    )
    replace_specials_mock.return_value = "@echobot echo I am @here in #channel-channel. See: <http://example.com> :simple_smile:"  # noqa:E501
    extract_emojis_mock = mocker.patch("omnibot.services.slack.parser.extract_emojis")
    emoji_ret = {":simple-smile": "simple_smile"}
    extract_emojis_mock.return_value = emoji_ret
    extract_emails_mock = mocker.patch("omnibot.services.slack.parser.extract_emails")
    extract_emails_mock.return_value = {}
    replace_emails_mock = mocker.patch("omnibot.services.slack.parser.replace_emails")
    replace_emails_mock.return_value = "@echobot echo I am @here in #channel-channel. See: <http://example.com> :simple_smile:"  # noqa:E501
    extract_urls_mock = mocker.patch("omnibot.services.slack.parser.extract_urls")
    url_ret = {"<http://example.com>": "http://example.com"}
    extract_urls_mock.return_value = url_ret
    replace_urls_mock = mocker.patch("omnibot.services.slack.parser.replace_urls")
    replace_urls_mock.return_value = "@echobot echo I am @here in #channel-channel. See: http://example.com :simple_smile:"  # noqa:E501
    extract_mentions_mock = mocker.patch(
        "omnibot.services.slack.parser.extract_mentions",
    )
    extract_mentions_mock.return_value = True
    extract_command_mock = mocker.patch("omnibot.services.slack.parser.extract_command")
    extract_command_mock.return_value = "echo I am @here in #channel-channel. See: http://example.com :simple_smile:"  # noqa:E501
    _message = Message(_bot, event, event_trace)
    assert _message.event == event
    assert _message.event_trace == event_trace
    assert _message.bot == _bot
    assert _message.subtype is None
    assert _message.text == event["text"]
    assert (
        _message.parsed_text
        == "@echobot echo I am @here in #channel-channel. See: http://example.com :simple_smile:"
    )  # noqa:E501
    assert (
        _message.command_text
        == "echo I am @here in #channel-channel. See: http://example.com :simple_smile:"
    )  # noqa:E501
    assert _message.directed is True
    assert _message.mentioned is True
    assert _message.channel_id == "C123456AB"
    assert _message.channel == channel_ret
    assert _message.user == event["user"]
    assert _message.ts == event["ts"]
    assert _message.thread_ts == event["thread_ts"]
    assert _message.team == {"name": _bot.team.name, "team_id": _bot.team.team_id}
    assert _message.bot_id is None
    assert _message.payload["sender_bot_id"] is None
    assert _message.channels == channels_ret
    assert _message.users == user_ret
    assert _message.specials == special_ret
    assert _message.emails == {}
    assert _message.urls == url_ret
    assert _message.match_type is None
    assert _message.match is None
    assert _message.event_trace == event_trace
    _message.set_match("command", "echo")
    assert _message.match_type == "command"
    assert _message.match == "echo"
    assert _message.payload["command"] == "echo"
    assert (
        _message.payload["args"]
        == "I am @here in #channel-channel. See: http://example.com :simple_smile:"
    )  # noqa:E501
    _message.set_match("regex", None)
    assert _message.match_type == "regex"

    event_copy = copy.deepcopy(event)
    event_copy["bot_id"] = "A12345678"
    with pytest.raises(MessageUnsupportedError):
        _message = Message(_bot, event_copy, event_trace)

    event_copy = copy.deepcopy(event)
    event_copy["subtype"] = "some_subtype"
    with pytest.raises(MessageUnsupportedError):
        _message = Message(_bot, event_copy, event_trace)

    event_copy = copy.deepcopy(event)
    event_copy["user"] = "USLACKBOT"
    with pytest.raises(MessageUnsupportedError):
        _message = Message(_bot, event_copy, event_trace)


def test_allowed_bot_message(mocker, settings_override):
    settings_override(
        ALLOWED_BOT_MESSAGES={
            "testteam": {
                "echobot": [
                    {"bot_id": "B12345678", "channel": "C123456AB"},
                    {"bot_id": "BSELF0000", "channel": "C123456AB"},
                ],
            },
        },
    )
    _team = Team.get_team_by_name("testteam")
    _bot = Bot.get_bot_by_name(_team, "echobot")
    _bot._bot_data["user_id"] = "A12345678"
    event = {
        "ts": "1234567.12",
        "bot_id": "B12345678",
        "subtype": "bot_message",
        "text": "My claim is stuck",
        "channel": "C123456AB",
    }
    event_trace = {}
    mocker.patch("omnibot.services.slack.get_user").return_value = {}
    mocker.patch("omnibot.services.slack.get_channel").return_value = {}
    mocker.patch(
        "omnibot.services.slack.get_bot_info",
    ).side_effect = lambda bot, bot_id: {
        "app_id": _bot.bot_id if bot_id == "BSELF0000" else "A00000000",
    }

    _message = Message(_bot, event, event_trace)
    assert _message.bot_id == "B12345678"
    assert _message.payload["sender_bot_id"] == "B12345678"
    assert _message.parsed_text == "My claim is stuck"
    assert _message.channel_id == "C123456AB"

    # Bot messages without a subtype are allowed too
    event_copy = copy.deepcopy(event)
    del event_copy["subtype"]
    _message = Message(_bot, event_copy, event_trace)
    assert _message.bot_id == "B12345678"

    # Other subtypes from an allowed bot are still ignored
    event_copy = copy.deepcopy(event)
    event_copy["subtype"] = "message_changed"
    with pytest.raises(MessageUnsupportedError):
        Message(_bot, event_copy, event_trace)

    # Allowed bot in another channel
    event_copy = copy.deepcopy(event)
    event_copy["channel"] = "C999999ZZ"
    with pytest.raises(MessageUnsupportedError):
        Message(_bot, event_copy, event_trace)

    # Another bot in the allowed channel
    event_copy = copy.deepcopy(event)
    event_copy["bot_id"] = "B87654321"
    with pytest.raises(MessageUnsupportedError):
        Message(_bot, event_copy, event_trace)

    # The receiving bot's own messages are ignored, even if allowed
    event_copy = copy.deepcopy(event)
    event_copy["bot_id"] = "BSELF0000"
    with pytest.raises(MessageUnsupportedError):
        Message(_bot, event_copy, event_trace)

    # Another receiving bot doesn't inherit the allowlist
    _other_bot = Bot.get_bot_by_name(_team, "pingbot")
    with pytest.raises(MessageUnsupportedError):
        Message(_other_bot, event, event_trace)

    # Slackbot is still ignored
    event_copy = copy.deepcopy(event)
    del event_copy["bot_id"]
    del event_copy["subtype"]
    event_copy["user"] = "USLACKBOT"
    with pytest.raises(MessageUnsupportedError):
        Message(_bot, event_copy, event_trace)


def test_allowed_message_subtype(mocker, settings_override):
    settings_override(
        ALLOWED_MESSAGE_SUBTYPES={"testteam": {"echobot": ["file_share"]}},
    )
    _team = Team.get_team_by_name("testteam")
    _bot = Bot.get_bot_by_name(_team, "echobot")
    event = {
        "ts": "1234567.12",
        "user": "U12345678",
        "subtype": "file_share",
        "text": "",
        "channel": "C123456AB",
    }
    event_trace = {}
    mocker.patch("omnibot.services.slack.get_user").return_value = {}
    mocker.patch("omnibot.services.slack.get_channel").return_value = {}

    _message = Message(_bot, event, event_trace)
    assert _message.subtype == "file_share"
    assert _message.channel_id == "C123456AB"

    # Other subtypes are still ignored
    event_copy = copy.deepcopy(event)
    event_copy["subtype"] = "message_changed"
    with pytest.raises(MessageUnsupportedError):
        Message(_bot, event_copy, event_trace)

    # Another receiving bot doesn't inherit the opt in
    _other_bot = Bot.get_bot_by_name(_team, "pingbot")
    with pytest.raises(MessageUnsupportedError):
        Message(_other_bot, event, event_trace)

    # Bots posting an allowed subtype are still ignored
    event_copy = copy.deepcopy(event)
    event_copy["bot_id"] = "B12345678"
    with pytest.raises(MessageUnsupportedError):
        Message(_bot, event_copy, event_trace)

    # Slackbot is still ignored
    event_copy = copy.deepcopy(event)
    event_copy["user"] = "USLACKBOT"
    with pytest.raises(MessageUnsupportedError):
        Message(_bot, event_copy, event_trace)


@pytest.mark.parametrize(
    ("entry", "bot_id", "channel", "allowed"),
    [
        ({"bot_id": "*", "channel": "C123456AB"}, "B87654321", "C123456AB", True),
        ({"bot_id": "*", "channel": "C123456AB"}, "B87654321", "C999999ZZ", False),
        ({"bot_id": "B12345678", "channel": "*"}, "B12345678", "C999999ZZ", True),
        ({"bot_id": "B12345678", "channel": "*"}, "B87654321", "C999999ZZ", False),
        ({"bot_id": "*", "channel": "*"}, "B87654321", "C999999ZZ", True),
        ({"bot_id": "*", "channel": "*"}, "BSELF0000", "C999999ZZ", False),
    ],
)
def test_allowed_bot_message_wildcard(
    mocker,
    settings_override,
    entry,
    bot_id,
    channel,
    allowed,
):
    settings_override(ALLOWED_BOT_MESSAGES={"testteam": {"echobot": [entry]}})
    _team = Team.get_team_by_name("testteam")
    _bot = Bot.get_bot_by_name(_team, "echobot")
    mocker.patch("omnibot.services.slack.get_user").return_value = {}
    mocker.patch("omnibot.services.slack.get_channel").return_value = {}
    mocker.patch(
        "omnibot.services.slack.get_bot_info",
    ).side_effect = lambda bot, sender: {
        "app_id": _bot.bot_id if sender == "BSELF0000" else "A00000000",
    }
    event = {
        "ts": "1234567.12",
        "bot_id": bot_id,
        "subtype": "bot_message",
        "text": "Deploy failed",
        "channel": channel,
    }

    if allowed:
        assert Message(_bot, event, {}).bot_id == bot_id
    else:
        with pytest.raises(MessageUnsupportedError):
            Message(_bot, event, {})
