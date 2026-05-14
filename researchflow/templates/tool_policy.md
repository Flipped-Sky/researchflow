ResearchFlow tools are atomic. The LLM orchestrates the workflow by choosing the next tool.

Do not call a nonexistent pipeline tool. Prefer:
route_research_intent -> create_research_plan -> web_search/web_fetch -> extract_page_insights
-> evaluate_sources -> generate_research_report -> validate_research_report -> save_research_report.
