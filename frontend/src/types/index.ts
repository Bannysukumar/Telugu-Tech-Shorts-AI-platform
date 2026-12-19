export type User = {
  id: string;
  name: string;
  email: string;
  role: string;
  is_active: boolean;
};

export type Video = {
  id: string;
  title: string;
  topic: string;
  category: string;
  difficulty: string;
  duration?: number;
  generation_status: string;
  publishing_status: string;
  created_at: string;
  published_at?: string | null;
  scheduled_publish_at?: string | null;
  youtube_video_id?: string | null;
  youtube_url?: string | null;
  error_message?: string | null;
  retry_count?: number;
  description?: string;
  hashtags?: string[];
  script?: Record<string, unknown> | null;
  thumbnail_url?: string | null;
  stream_url?: string | null;
  download_url?: string | null;
  has_video?: boolean;
  has_audio?: boolean;
  has_subtitles?: boolean;
  current_stage?: string;
};

export type Paginated<T> = {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
};

export type Job = {
  id: string;
  job_type: string;
  video_id: string;
  status: string;
  progress: number;
  current_stage: string;
  error_message?: string | null;
  attempts: number;
};
