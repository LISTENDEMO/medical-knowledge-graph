export type GraphNode = {
  id: string;
  name: string;
  label: string;
  symbolSize?: number;
  itemStyle?: { color: string };
};

export type GraphEdge = {
  id: string;
  source: string;
  target: string;
  label: string;
};

export type Section = {
  heading: string;
  items: string[];
};

export type Evidence = {
  title: string;
  text: string;
  type: string;
};

export type AskResponse = {
  session_id?: string;
  question: string;
  intent: string;
  answer: string;
  result: {
    title: string;
    summary: string;
    sections: Section[];
    evidence: Evidence[];
    graph: {
      nodes: GraphNode[];
      edges: GraphEdge[];
    };
  };
  answer_structured?: StructuredAnswer;
};

export type StructuredAnswer = {
  summary: string;
  findings: { label: string; items: string[] }[];
  warnings: string[];
  followups: string[];
  display_text: string;
};

export type ChatMessage = {
  role: 'user' | 'assistant';
  content: string;
  structured_json?: string | null;
  created_at?: string;
};

export type ChatSession = {
  id: string;
  title: string;
  memory: string;
  updated_at: string;
  last_message: string;
};

export type StreamEvent =
  | { type: 'session'; data: { session_id: string; memory: string } }
  | { type: 'structure'; data: Pick<AskResponse, 'intent' | 'result' | 'answer_structured'> }
  | { type: 'answer'; data: StructuredAnswer }
  | { type: 'token'; data: { text: string } }
  | { type: 'done'; data: { session_id: string; memory: string } };
