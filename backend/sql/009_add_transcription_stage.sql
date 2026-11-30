-- Migration 009 adds the sheet-music transcription stage that runs after Demucs.
-- processing_stage is the latest stage the worker reported (SEPARATION or
-- TRANSCRIPTION); clients show it only while the job is active.
-- transcription_results maps each pitched stem to its private MIDI and MusicXML
-- object keys plus a per-stem error, e.g.
-- {"piano": {"midi": "results/.../piano.mid", "musicxml": null, "error": "..."}}.
ALTER TABLE jobs
ADD COLUMN IF NOT EXISTS processing_stage TEXT,
ADD COLUMN IF NOT EXISTS transcription_results JSONB;
