export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export type TaskSummary = {
  task_id: string;
  topic: string;
  status: string;
  current_step: string;
  updated_at?: string;
  source_count: number;
  evaluation_count: number;
  report_path?: string | null;
};

export type ResearchTaskState = {
  task_id: string;
  topic: string;
  status: string;
  current_step: string;
  completed_steps: string[];
  research_plan?: {
    research_questions: string[];
    search_keywords: string[];
    expected_sections: string[];
    success_criteria: string[];
    suggested_source_types: string[];
  } | null;
  source_insights: Array<{
    source_url: string;
    title: string;
    summary: string;
    key_points: string[];
    evidence: string[];
    source_type: string;
  }>;
  source_evaluations: Array<{
    source_url: string;
    credibility: string;
    relevance: string;
    freshness: string;
    issues: string[];
  }>;
  report_path?: string | null;
  trace: {
    events: TraceEvent[];
  };
};

export type TraceEvent = {
  timestamp: string;
  step: string;
  message: string;
  data?: Record<string, unknown>;
};

export type MemoryResult = {
  memory_id: string;
  source_path: string;
  start_line: number;
  end_line: number;
  title: string;
  snippet: string;
  score: number;
  text_score: number;
  vector_score: number;
};
