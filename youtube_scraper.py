#!/usr/bin/env python3
"""
YouTube Transcript Scraper
Watches YouTube channels for new videos, fetches transcripts, summarizes them, and saves to Supabase.
"""

import os
import re
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from urllib.parse import urlparse

from dotenv import load_dotenv
from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi
from supabase import create_client, Client
from anthropic import Anthropic

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Initialize clients
youtube = build('youtube', 'v3', developerKey=os.getenv('YOUTUBE_API_KEY'))
supabase: Client = create_client(os.getenv('SUPABASE_URL'), os.getenv('SUPABASE_KEY'))
anthropic_client = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))


def extract_channel_handle(channel_url: str) -> str:
    """Extract channel handle from YouTube URL"""
    parsed = urlparse(channel_url)
    path = parsed.path
    # Handle formats like /@username or /c/username or /channel/UC...
    if '/@' in path:
        return path.split('/@')[1].strip('/')
    elif '/c/' in path:
        return path.split('/c/')[1].strip('/')
    elif '/channel/' in path:
        return path.split('/channel/')[1].strip('/')
    else:
        raise ValueError(f"Invalid channel URL format: {channel_url}")


def get_channel_id_from_handle(handle: str) -> Optional[str]:
    """Convert channel handle to channel ID using YouTube API"""
    try:
        # Try searching by handle
        request = youtube.search().list(
            part='snippet',
            q=handle,
            type='channel',
            maxResults=1
        )
        response = request.execute()

        if response['items']:
            return response['items'][0]['snippet']['channelId']

        logger.warning(f"Could not find channel ID for handle: {handle}")
        return None
    except Exception as e:
        logger.error(f"Error getting channel ID for {handle}: {e}")
        return None


def get_recent_videos(channel_id: str, hours: int = 6) -> List[Dict]:
    """Fetch recent videos from a channel"""
    try:
        # Calculate time threshold
        published_after = (datetime.utcnow() - timedelta(hours=hours)).isoformat() + 'Z'

        request = youtube.search().list(
            part='snippet',
            channelId=channel_id,
            type='video',
            order='date',
            publishedAfter=published_after,
            maxResults=10
        )
        response = request.execute()

        videos = []
        for item in response.get('items', []):
            videos.append({
                'video_id': item['id']['videoId'],
                'channel_id': channel_id,
                'channel_name': item['snippet']['channelTitle'],
                'title': item['snippet']['title'],
                'description': item['snippet']['description'],
                'published_at': item['snippet']['publishedAt']
            })

        return videos
    except Exception as e:
        logger.error(f"Error fetching videos for channel {channel_id}: {e}")
        return []


def video_exists_in_db(video_id: str) -> bool:
    """Check if video already exists in Supabase"""
    try:
        result = supabase.table('videos').select('id').eq('video_id', video_id).execute()
        return len(result.data) > 0
    except Exception as e:
        logger.error(f"Error checking if video exists: {e}")
        return False


def get_transcript(video_id: str) -> Optional[str]:
    """Fetch transcript for a video"""
    try:
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
        transcript = ' '.join([entry['text'] for entry in transcript_list])
        return transcript
    except Exception as e:
        logger.error(f"Error fetching transcript for video {video_id}: {e}")
        return None


def extract_links_from_description(description: str) -> List[str]:
    """Extract URLs from video description"""
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
    links = re.findall(url_pattern, description)
    return links


def summarize_transcript(transcript: str, video_title: str) -> str:
    """Summarize transcript using Claude Haiku"""
    try:
        prompt = f"""Analyze this YouTube video transcript and provide a concise summary (max 25 lines) covering:

- Overview: What is this video about?
- Value Proposition: What value does it offer viewers?
- Key Gotchas: Important warnings, limitations, or challenges mentioned
- Cost: Any pricing, investment, or resource requirements discussed
- Simplicity: How approachable/complex is the topic?
- Action Items: Concrete takeaways or next steps

Video Title: {video_title}

Transcript:
{transcript}

Provide a clear, structured summary:"""

        message = anthropic_client.messages.create(
            model="claude-3-5-haiku-20241022",
            max_tokens=1024,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        summary = message.content[0].text
        return summary
    except Exception as e:
        logger.error(f"Error summarizing transcript: {e}")
        return f"Error generating summary: {str(e)}"


def save_to_supabase(video_data: Dict, transcript: str, summary: str, links: List[str]):
    """Save video data to Supabase"""
    try:
        data = {
            'video_id': video_data['video_id'],
            'channel_id': video_data['channel_id'],
            'channel_name': video_data['channel_name'],
            'title': video_data['title'],
            'description': video_data['description'],
            'published_at': video_data['published_at'],
            'raw_transcript': transcript,
            'summary': summary,
            'metadata_links': links
        }

        result = supabase.table('videos').insert(data).execute()
        logger.info(f"Successfully saved video: {video_data['title']}")
        return result
    except Exception as e:
        logger.error(f"Error saving to Supabase: {e}")
        return None


def process_video(video_data: Dict):
    """Process a single video: fetch transcript, summarize, and save"""
    video_id = video_data['video_id']
    title = video_data['title']

    logger.info(f"Processing video: {title} ({video_id})")

    # Check if already processed
    if video_exists_in_db(video_id):
        logger.info(f"Video already exists in database, skipping: {video_id}")
        return

    # Get transcript
    transcript = get_transcript(video_id)
    if not transcript:
        logger.warning(f"Could not fetch transcript for: {title}")
        return

    # Extract links
    links = extract_links_from_description(video_data['description'])

    # Summarize
    logger.info(f"Summarizing transcript for: {title}")
    summary = summarize_transcript(transcript, title)

    # Save to Supabase
    save_to_supabase(video_data, transcript, summary, links)


def load_channels() -> List[str]:
    """Load channel URLs from channels.txt"""
    try:
        with open('channels.txt', 'r') as f:
            channels = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        return channels
    except Exception as e:
        logger.error(f"Error loading channels.txt: {e}")
        return []


def main():
    """Main execution function"""
    logger.info("=" * 50)
    logger.info("Starting YouTube Transcript Scraper")
    logger.info("=" * 50)

    # Load channels
    channel_urls = load_channels()
    if not channel_urls:
        logger.error("No channels found in channels.txt")
        return

    logger.info(f"Loaded {len(channel_urls)} channel(s)")

    # Process each channel
    for channel_url in channel_urls:
        logger.info(f"Processing channel: {channel_url}")

        # Extract handle and get channel ID
        try:
            handle = extract_channel_handle(channel_url)
            channel_id = get_channel_id_from_handle(handle)

            if not channel_id:
                logger.warning(f"Skipping channel (could not resolve ID): {channel_url}")
                continue

            logger.info(f"Channel ID: {channel_id}")

            # Get recent videos (last 6 hours)
            videos = get_recent_videos(channel_id, hours=6)
            logger.info(f"Found {len(videos)} recent video(s)")

            # Process each video
            for video in videos:
                try:
                    process_video(video)
                except Exception as e:
                    logger.error(f"Error processing video {video['video_id']}: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error processing channel {channel_url}: {e}")
            continue

    logger.info("=" * 50)
    logger.info("Scraper run completed")
    logger.info("=" * 50)


if __name__ == "__main__":
    main()
