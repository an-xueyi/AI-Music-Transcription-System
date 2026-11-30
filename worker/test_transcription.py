"""Test the transcription stage without loading Basic Pitch or music21."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, call, patch

import processing
import transcription


def fake_basic_pitch():
    """Return a (predict, model) pair whose MIDI object writes a small file."""
    midi_data = MagicMock()
    midi_data.write.side_effect = lambda path: Path(path).write_bytes(b"MThd")
    predict = MagicMock(return_value=({}, midi_data, []))
    return predict, "model"


class TranscribeStemTest(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())
        self.wav_path = self.directory / "piano.wav"
        self.wav_path.write_bytes(b"RIFF")

    @patch("transcription._convert_midi_to_musicxml")
    @patch("transcription._load_basic_pitch", side_effect=fake_basic_pitch)
    def test_success_produces_midi_and_musicxml(self, _load, convert):
        result = transcription.transcribe_stem(self.wav_path, self.directory)

        self.assertEqual(result["midi"], self.directory / "piano.mid")
        self.assertTrue(result["midi"].exists())
        self.assertEqual(result["musicxml"], self.directory / "piano.musicxml")
        self.assertIsNone(result["error"])
        convert.assert_called_once_with(result["midi"], result["musicxml"])

    @patch(
        "transcription._convert_midi_to_musicxml",
        side_effect=ValueError("bad tuplet"),
    )
    @patch("transcription._load_basic_pitch", side_effect=fake_basic_pitch)
    def test_musicxml_failure_keeps_midi(self, _load, _convert):
        result = transcription.transcribe_stem(self.wav_path, self.directory)

        self.assertTrue(result["midi"].exists())
        self.assertIsNone(result["musicxml"])
        self.assertEqual(result["error"], "MusicXML conversion failed: bad tuplet")

    @patch("transcription._convert_midi_to_musicxml")
    @patch(
        "transcription._load_basic_pitch",
        side_effect=RuntimeError("onnx missing"),
    )
    def test_model_failure_is_recorded_not_raised(self, _load, convert):
        result = transcription.transcribe_stem(self.wav_path, self.directory)

        self.assertEqual(
            result,
            {
                "midi": None,
                "musicxml": None,
                "error": "MIDI transcription failed: onnx missing",
            },
        )
        convert.assert_not_called()


class TranscribeAndUploadStemsTest(unittest.TestCase):
    def setUp(self):
        self.workspace = Path(tempfile.mkdtemp())
        self.separated_dir = self.workspace / "demucs-output"
        self.separated_dir.mkdir()
        for stem in ("drums", "piano", "vocals"):
            (self.separated_dir / f"{stem}.wav").write_bytes(b"RIFF")

    def fake_transcribe(self, wav_path, output_dir):
        midi_path = output_dir / f"{wav_path.stem}.mid"
        if wav_path.stem == "piano":
            # Library errors may quote the private temporary path.
            return {
                "midi": midi_path,
                "musicxml": None,
                "error": f"MusicXML conversion failed: {self.workspace}/x.mid",
            }
        return {
            "midi": midi_path,
            "musicxml": output_dir / f"{wav_path.stem}.musicxml",
            "error": None,
        }

    @patch("processing.raise_if_job_cancelled")
    @patch("processing.update_job_status")
    @patch(
        "processing.upload_result_file",
        side_effect=lambda job_id, path, _type: f"results/{job_id}/{path.name}",
    )
    def test_pitched_stems_are_uploaded_and_errors_recorded(
        self,
        upload,
        update_status,
        _cancel_check,
    ):
        with patch("processing.transcribe_stem", side_effect=self.fake_transcribe) as transcribe:
            results = processing.transcribe_and_upload_stems(
                "job-1",
                self.separated_dir,
                self.workspace,
                "worker-1",
            )

        # Drums are unpitched and must never reach the model.
        self.assertEqual(
            [c.args[0].stem for c in transcribe.call_args_list],
            ["piano", "vocals"],
        )
        self.assertEqual(
            results,
            {
                "piano": {
                    "midi": "results/job-1/piano.mid",
                    "musicxml": None,
                    "error": "MusicXML conversion failed: <job-workspace>/x.mid",
                },
                "vocals": {
                    "midi": "results/job-1/vocals.mid",
                    "musicxml": "results/job-1/vocals.musicxml",
                    "error": None,
                },
            },
        )
        self.assertEqual(upload.call_count, 3)
        # The stage is announced first and progress ends at 99 before COMPLETED.
        self.assertEqual(
            update_status.call_args_list,
            [
                call("job-1", "worker-1", "PROCESSING", 75, stage="TRANSCRIPTION"),
                call("job-1", "worker-1", "PROCESSING", 87),
                call("job-1", "worker-1", "PROCESSING", 99),
            ],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
