import type { ResearchTaskState } from "../types";

type Props = {
  task: ResearchTaskState | null;
};

export default function TracePanel({ task }: Props) {
  if (!task) return <p className="muted">No active task.</p>;
  const events = task.trace?.events ?? [];
  if (events.length === 0) return <p className="muted">No trace events yet.</p>;

  return (
    <div className="trace-list">
      {events.slice().reverse().map((event, index) => (
        <article key={`${event.timestamp}-${index}`} className="trace-item">
          <div className="trace-head">
            <strong>{event.step}</strong>
            <time>{new Date(event.timestamp).toLocaleString()}</time>
          </div>
          <p>{event.message}</p>
          {event.data && <pre>{JSON.stringify(event.data, null, 2)}</pre>}
        </article>
      ))}
    </div>
  );
}
