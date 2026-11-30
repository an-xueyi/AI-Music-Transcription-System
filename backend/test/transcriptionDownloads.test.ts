/* Verify transcription download links are signed only for files that exist. */
import assert from "node:assert/strict";
import test from "node:test";

process.env.S3_ENDPOINT = "http://127.0.0.1:9000";
process.env.S3_REGION = "us-east-1";
process.env.S3_ACCESS_KEY_ID = "test-access-key";
process.env.S3_SECRET_ACCESS_KEY = "test-secret-key";
process.env.S3_BUCKET = "test-bucket";

// Presigning is a local computation, so no storage server is contacted.
const { createTranscriptionDownloadUrls } = await import(
  "../src/services/audioStorage.js"
);

test("missing files get no URL and keep their stem error", async () => {
  const transcriptions = await createTranscriptionDownloadUrls({
    vocals: {
      midi: "results/job/vocals.mid",
      musicxml: "results/job/vocals.musicxml",
      error: null,
    },
    piano: {
      midi: "results/job/piano.mid",
      musicxml: null,
      error: "MusicXML conversion failed: bad tuplet",
    },
    bass: { midi: null, musicxml: null, error: "MIDI transcription failed" },
  });

  assert.match(transcriptions.vocals?.midi ?? "", /results\/job\/vocals\.mid\?/);
  assert.match(
    transcriptions.vocals?.musicxml ?? "",
    /results\/job\/vocals\.musicxml\?/,
  );
  assert.equal(transcriptions.vocals?.error, null);

  assert.match(transcriptions.piano?.midi ?? "", /piano\.mid\?/);
  assert.equal("musicxml" in (transcriptions.piano ?? {}), false);
  assert.equal(
    transcriptions.piano?.error,
    "MusicXML conversion failed: bad tuplet",
  );

  assert.deepEqual(transcriptions.bass, { error: "MIDI transcription failed" });
});
