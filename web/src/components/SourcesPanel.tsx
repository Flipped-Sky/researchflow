import type { ResearchTaskState } from "../types";

type Props = {
  task: ResearchTaskState | null;
};

export default function SourcesPanel({ task }: Props) {
  if (!task) return <p className="muted">No active task.</p>;
  if (task.source_insights.length === 0) return <p className="muted">No source insights yet.</p>;

  return (
    <div className="source-list">
      {task.source_insights.map((source) => {
        const evaluation = task.source_evaluations.find((item) => item.source_url === source.source_url);
        return (
          <article key={source.source_url} className="source-item">
            <h3>{source.title || source.source_url}</h3>
            <p>{source.summary}</p>
            <a href={source.source_url} target="_blank" rel="noreferrer">{source.source_url}</a>
            {evaluation && (
              <div className="source-eval">
                <span>{evaluation.credibility}</span>
                <span>{evaluation.relevance}</span>
                <span>{evaluation.freshness}</span>
              </div>
            )}
          </article>
        );
      })}
    </div>
  );
}
