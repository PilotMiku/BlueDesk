"""Exercise both pycaw interfaces without loading Windows COM or audio hardware."""
import sys
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

from bluedesk.platform.windows import WindowsPlatform


@pytest.mark.parametrize("modern", [True, False], ids=["AudioDevice", "IMMDevice"])
def test_volume_controls(monkeypatch, modern):
    endpoint = Mock()
    endpoint.GetMasterVolumeLevelScalar.return_value = 0.42
    speakers = SimpleNamespace(Activate=Mock())
    comtypes = SimpleNamespace(CoInitialize=Mock())
    api = SimpleNamespace(AudioUtilities=SimpleNamespace(GetSpeakers=Mock(return_value=speakers)))
    if modern:
        speakers.EndpointVolume = endpoint
    else:
        comtypes.CLSCTX_ALL = 23
        api.IAudioEndpointVolume = SimpleNamespace(_iid_="volume-interface")
        speakers.Activate.return_value.QueryInterface.return_value = endpoint
    monkeypatch.setitem(sys.modules, "comtypes", comtypes)
    monkeypatch.setitem(sys.modules, "pycaw", SimpleNamespace(pycaw=api))
    monkeypatch.setitem(sys.modules, "pycaw.pycaw", api)

    platform = WindowsPlatform()
    assert platform.get_output_volume() == 42
    platform.set_output_volume(75)
    platform.set_output_muted(True)
    endpoint.SetMasterVolumeLevelScalar.assert_called_once_with(0.75, None)
    endpoint.SetMute.assert_called_once_with(1, None)
    if modern:
        speakers.Activate.assert_not_called()
    else:
        assert speakers.Activate.call_args_list == [call("volume-interface", 23, None)] * 3
        assert speakers.Activate.return_value.QueryInterface.call_args_list == [
            call(api.IAudioEndpointVolume)
        ] * 3
