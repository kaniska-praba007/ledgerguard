"""S3 PR 7.0: the contract for connecting a chat app. The bot itself is PR 7a."""

from typing import get_args

import pytest

from app.api.models import channels as c
from tests.test_s2_contract import _model_fields, _ts_interfaces


@pytest.mark.parametrize("model", [c.LinkedChannel, c.MyChannels, c.ChannelLinkCode])
def test_s3_channel_contract_matches_types_ts(model):
    assert _model_fields(model) == _ts_interfaces()[model.__name__]


def test_s3_channel_contract_names():
    assert get_args(c.ChannelName) == ("telegram",)
