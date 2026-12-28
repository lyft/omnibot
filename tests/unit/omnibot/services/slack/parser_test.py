from omnibot.services.slack.parser import extract_mentions
from omnibot.services.slack.parser import extract_users
from omnibot.services.slack.parser import unextract_channels
from omnibot.services.slack.parser import unextract_users


def test_extract_user():
    assert extract_users("<@W024BE7LH|logan-smith>", "ball") == {
        "<@W024BE7LH|logan-smith>": "logan-smith",
    }
    assert extract_users("<@U024BE7LH|logan-smith>", "ball") == {
        "<@U024BE7LH|logan-smith>": "logan-smith",
    }


# we do not support G so nothing should be returned
def test_not_supported_extract():
    assert extract_users("<@G024BE7LH|logan-smith>", "ball") == {}


def test_extract_mentions(mocker):
    mock_bot = mocker.patch("omnibot.services.slack.bot.Bot")
    mock_bot.return_value.name = "omnibot"
    assert extract_mentions("@omnibot testcommand", mock_bot.return_value, {})
    assert extract_mentions("@omnibot\u00A0testcommand", mock_bot.return_value, {})
    assert not extract_mentions("@omnibottestcommand", mock_bot.return_value, {})


def test_unextract_users_with_shared_prefix(mocker):
    users = {
        "@bob": {"id": "U1", "name": "bob"},
        "@bobby": {"id": "U2", "name": "bobby"},
    }
    mocker.patch(
        "omnibot.services.slack.get_user_by_name",
        side_effect=lambda bot, name: users.get(name, {}),
    )
    assert (
        unextract_users("@bob, @bobby and @bob-by: hi", mocker.Mock())
        == "<@U1|bob>, <@U2|bobby> and @bob-by: hi"
    )


def test_unextract_channels_with_shared_prefix(mocker):
    channels = {
        "#eng": {"id": "C1", "name": "eng"},
        "#eng-infra": {"id": "C2", "name": "eng-infra"},
    }
    mocker.patch(
        "omnibot.services.slack.get_channel_by_name",
        side_effect=lambda bot, name: channels.get(name),
    )
    assert (
        unextract_channels("#eng and #eng-infra.", mocker.Mock())
        == "<#C1|eng> and <#C2|eng-infra>."
    )
