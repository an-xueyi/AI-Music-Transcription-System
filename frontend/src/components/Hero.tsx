/* Static heading that identifies the application and summarizes its workflow. */
export function Hero() {
  return (
    <section className="hero-section">
      <p className="eyebrow">AI Music Transcription System</p>
      <h1>Upload a song. Separate the stems. Get the sheet music.</h1>
      <p className="hero-copy">
        A full-stack music transcription pipeline using React, Express,
        PostgreSQL, MinIO, Kafka, WebSockets, and Python workers running
        Demucs and Basic Pitch.
      </p>
    </section>
  );
}
