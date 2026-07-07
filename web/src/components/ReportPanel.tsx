import ReactMarkdown from "react-markdown";

type Props = {
  report: string;
};

export default function ReportPanel({ report }: Props) {
  if (!report.trim()) {
    return <p className="muted">No report has been saved for the active task.</p>;
  }
  return (
    <div className="markdown-preview">
      <ReactMarkdown>{report}</ReactMarkdown>
    </div>
  );
}
