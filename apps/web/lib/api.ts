export const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export type Subject = "math" | "science" | "english" | "study_skills" | "general";
export type TutorMode = "learn" | "hint" | "practice" | "grade";

export type ChatRequest = {
  student_id: string;
  session_id: string;
  message: string;
  subject: Subject;
  grade_level: string;
  locale: string;
  mode: TutorMode;
  attachment_ids?: string[];
};

export type Source = {
  title: string;
  snippet: string;
  source_type: string;
  score: number;
};

export type TutorReply = {
  answer: string;
  next_step: string;
  mode: TutorMode;
  provider: {
    provider: string;
    model: string;
    reason: string;
  };
  safety: {
    level: string;
    reason: string;
    student_message?: string | null;
  };
  sources: Source[];
  mastery_delta: number;
};

export type PracticeItem = {
  prompt: string;
  hint: string;
  answer_key: string;
  skill: string;
  difficulty: string;
};

export type ProgressSnapshot = {
  student_id: string;
  sessions: number;
  messages: number;
  mastery: Record<string, number>;
  weak_skills: string[];
  next_lessons: string[];
  daily_tokens_used: number;
  daily_token_budget: number;
};

export async function fetchProgress(studentId: string): Promise<ProgressSnapshot> {
  const response = await fetch(`${apiBaseUrl}/api/progress/${encodeURIComponent(studentId)}`, {
    cache: "no-store"
  });
  if (!response.ok) {
    throw new Error("Could not load progress.");
  }
  return response.json();
}

export async function fetchPractice(input: {
  student_id: string;
  subject: Subject;
  skill: string;
  difficulty: "easy" | "medium" | "hard";
  count: number;
}): Promise<PracticeItem[]> {
  const response = await fetch(`${apiBaseUrl}/api/practice`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input)
  });
  if (!response.ok) {
    throw new Error("Could not create practice.");
  }
  const data = await response.json();
  return data.items;
}
