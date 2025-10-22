-- Create the videos table in Supabase
-- Run this in your Supabase SQL Editor (Database -> SQL Editor)

CREATE TABLE IF NOT EXISTS videos (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  video_id TEXT UNIQUE NOT NULL,
  channel_id TEXT NOT NULL,
  channel_name TEXT NOT NULL,
  title TEXT NOT NULL,
  description TEXT,
  published_at TIMESTAMP WITH TIME ZONE NOT NULL,
  raw_transcript TEXT,
  summary TEXT,
  metadata_links JSONB,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create index for faster lookups
CREATE INDEX IF NOT EXISTS idx_video_id ON videos(video_id);
CREATE INDEX IF NOT EXISTS idx_channel_id ON videos(channel_id);
CREATE INDEX IF NOT EXISTS idx_published_at ON videos(published_at DESC);

-- Enable Row Level Security (optional, but recommended)
ALTER TABLE videos ENABLE ROW LEVEL SECURITY;

-- Create policy to allow all operations (adjust based on your security needs)
CREATE POLICY "Allow all operations" ON videos FOR ALL USING (true);
