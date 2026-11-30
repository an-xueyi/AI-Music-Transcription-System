"""Transcribe one separated stem into MIDI and, best-effort, MusicXML."""

from functools import cache
from pathlib import Path

# Drums have no stable pitch, so Basic Pitch would only produce noise notes.
UNPITCHED_STEMS = {"drums"}


@cache
def _load_basic_pitch():
    """Import Basic Pitch and load its ONNX model once per worker process."""
    # Imported lazily so mock mode and unit tests never load the model stack.
    from basic_pitch import ICASSP_2022_MODEL_PATH
    from basic_pitch.inference import Model, predict

    return predict, Model(ICASSP_2022_MODEL_PATH)


def _convert_midi_to_musicxml(midi_path: Path, musicxml_path: Path) -> None:
    from music21 import converter

    # music21 quantizes note timing while parsing MIDI, which is what makes the
    # result readable as notation instead of a literal millisecond grid.
    converter.parse(str(midi_path)).write("musicxml", fp=str(musicxml_path))


def transcribe_stem(wav_path: Path, output_dir: Path) -> dict:
    """
    Return {"midi": Path | None, "musicxml": Path | None, "error": str | None}.

    Model and conversion failures are recorded instead of raised: one bad stem
    must not throw away the separation result or the other transcriptions.
    """
    midi_path = output_dir / f"{wav_path.stem}.mid"
    musicxml_path = output_dir / f"{wav_path.stem}.musicxml"

    try:
        predict, model = _load_basic_pitch()
        # predict returns (model_output, PrettyMIDI, note_events).
        _, midi_data, _ = predict(str(wav_path), model)
        midi_data.write(str(midi_path))
    except Exception as error:
        return {"midi": None, "musicxml": None, "error": f"MIDI transcription failed: {error}"}

    try:
        _convert_midi_to_musicxml(midi_path, musicxml_path)
    except Exception as error:
        return {"midi": midi_path, "musicxml": None, "error": f"MusicXML conversion failed: {error}"}

    return {"midi": midi_path, "musicxml": musicxml_path, "error": None}
