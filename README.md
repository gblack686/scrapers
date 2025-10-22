# YouTube Transcript Scraper

Automatically watch YouTube channels for new videos, fetch transcripts, summarize them using Claude Haiku, and save everything to Supabase.

## Features

- Monitors YouTube channels every 6 hours for new videos
- Fetches video transcripts automatically
- Summarizes content (overview, value prop, gotchas, cost, simplicity)
- Extracts links from video descriptions
- Stores raw transcripts, summaries, and metadata in Supabase
- Runs on Windows Task Scheduler (no manual intervention needed)

## Prerequisites

- Python 3.8 or higher
- Windows OS
- YouTube Data API v3 key
- Supabase account and project
- Anthropic API key

## Setup Instructions

### 1. Clone and Install Dependencies

```bash
cd scrapers
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Get API Keys

#### YouTube Data API Key
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Enable "YouTube Data API v3"
4. Create credentials (API Key)
5. Copy the API key

#### Supabase Setup
1. Go to [Supabase](https://supabase.com/)
2. Create a new project
3. Go to Settings > API
4. Copy your project URL and `anon` key
5. Go to SQL Editor and run the contents of `supabase_schema.sql`

#### Anthropic API Key
1. Go to [Anthropic Console](https://console.anthropic.com/)
2. Create an API key
3. Copy the key

### 3. Configure Environment Variables

```bash
# Copy the example file
copy .env.example .env

# Edit .env and add your API keys
notepad .env
```

Fill in all the values in `.env`:
```
YOUTUBE_API_KEY=your_actual_key_here
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_KEY=your_actual_key_here
ANTHROPIC_API_KEY=your_actual_key_here
```

### 4. Add YouTube Channels

Edit `channels.txt` and add one channel URL per line:

```
https://www.youtube.com/@Mark_Kashef
https://www.youtube.com/@AnotherChannel
```

### 5. Test the Scraper

Run manually to test:

```bash
python youtube_scraper.py
```

Check `scraper.log` for output. Verify data appears in your Supabase dashboard.

### 6. Setup Windows Task Scheduler

#### Option A: Using Task Scheduler GUI

1. Open Task Scheduler (search in Start menu)
2. Click "Create Basic Task"
3. Name: `YouTube Scraper`
4. Trigger: Daily
5. Start date/time: Today, pick a start time
6. Recur every: 1 days
7. Action: Start a program
8. Program/script: Browse to `run_scraper.bat` in this folder
9. Finish the wizard
10. Right-click the task > Properties
11. Go to Triggers tab > Edit
12. Check "Repeat task every" > Set to 6 hours
13. Duration: Indefinitely
14. Click OK

#### Option B: Using Command Line

Run PowerShell as Administrator:

```powershell
$action = New-ScheduledTaskAction -Execute "C:\path\to\scrapers\run_scraper.bat"
$trigger = New-ScheduledTaskTrigger -Daily -At 9am -RepetitionInterval (New-TimeSpan -Hours 6)
Register-ScheduledTask -TaskName "YouTube Scraper" -Action $action -Trigger $trigger -Description "Scrapes YouTube transcripts every 6 hours"
```

Replace `C:\path\to\scrapers\` with the actual path.

### 7. Verify It's Working

- Check `scraper.log` after each run
- Verify new videos appear in Supabase
- Check Task Scheduler history for errors

## Configuration

### Changing the Schedule

Edit the Task Scheduler trigger to run more/less frequently (minimum recommended: 1 hour).

### Adding More Channels

Simply add more URLs to `channels.txt`, one per line.

### Customizing Summary Format

Edit the `summarize_transcript()` function in `youtube_scraper.py` to adjust the prompt sent to Claude.

## Costs

### YouTube API
- Free tier: 10,000 quota units/day
- Each channel search: ~100 units
- Typical usage: ~200-500 units per run (2-5 channels)
- **Cost: FREE** (within quota)

### Anthropic Claude Haiku
- $0.25 per 1M input tokens
- $1.25 per 1M output tokens
- Average transcript: ~3,000 tokens
- Summary output: ~500 tokens
- **Cost per video: ~$0.001** (0.1 cent)

### Supabase
- Free tier: 500MB database, 2GB bandwidth
- **Cost: FREE** (for small-medium usage)

**Total estimated monthly cost:** $1-5 depending on video volume

## Troubleshooting

### "No transcript available"
Some videos don't have transcripts (disabled by creator, live streams, very new videos). The scraper will skip these.

### "Quota exceeded" error
You've hit YouTube API quota limits. Wait 24 hours or reduce check frequency.

### Task Scheduler not running
- Check if the batch file path is correct
- Run the batch file manually to see errors
- Check Task Scheduler history for failure reasons
- Ensure the task runs "whether user is logged on or not"

### Import errors
Make sure you activated the virtual environment:
```bash
venv\Scripts\activate
pip install -r requirements.txt
```

## File Structure

```
scrapers/
├── youtube_scraper.py      # Main scraper script
├── run_scraper.bat         # Windows batch file for Task Scheduler
├── requirements.txt        # Python dependencies
├── channels.txt           # YouTube channels to monitor
├── .env                   # Your API keys (DO NOT COMMIT)
├── .env.example          # Example environment file
├── supabase_schema.sql   # Database schema
├── scraper.log           # Log file (auto-generated)
└── README.md             # This file
```

## Security Notes

- Never commit `.env` to git (it's in `.gitignore`)
- Keep your API keys private
- Use Supabase Row Level Security policies for production
- The `anon` key is safe for client-side use but consider service role key for production

## Next Steps

- Add email notifications on errors
- Support for playlists
- Video categorization
- Sentiment analysis on summaries
- Export summaries to markdown files
