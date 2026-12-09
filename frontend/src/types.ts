export interface QuizQuestion {
  id?: string;
  question_type?: 'mcq' | 'true_false' | 'short_answer';
  question_text: string;
  options: string[];
  correct_answer: string;
  explanation: string;
}

export interface Quiz {
  questions: QuizQuestion[];
}

export interface Lesson {
  id?: string;
  lesson_title: string;
  content_summary?: string; // Kept for backwards compatibility
  explanation: string;
  important_notes: string[];
  real_world_examples: string[];
  summary: string;
  key_takeaways: string[];
}

export interface Module {
  id?: string;
  module_number: number;
  module_title: string;
  objectives: string[];
  lessons: Lesson[];
  quiz: Quiz;
}

export interface CourseBlueprint {
  id?: string;
  course_title: string;
  description: string;
  difficulty_level?: string;
  estimated_learning_time?: string;
  prerequisites?: string[];
  last_accessed_at?: string;
  created_at?: string;
  initial_lesson_id?: string;
  modules: Module[];
}

export interface DatabaseCourseSummary {
  id: string;
  title: string;
  description: string;
  difficulty_level?: string;
  estimated_learning_time?: string;
  prerequisites?: string[];
  last_accessed_at?: string;
  created_at: string;
}

export interface QuizAttempt {
  id: string;
  module_id: string;
  score: number;
  total_questions: number;
  completed_at: string;
  module_title: string;
  course_title: string;
}

export interface DashboardStats {
  total_study_time_seconds: number;
  quiz_attempts: QuizAttempt[];
  streak_days: number;
  study_history: { date: string; seconds: number }[];
}

export interface LessonSearchResult {
  id: string;
  lesson_title: string;
  explanation: string;
  summary: string;
  module_title: string;
  module_number: number;
  course_id: string;
  course_title: string;
}
