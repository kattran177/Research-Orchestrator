# Enhanced Local Research Orchestrator

A free, local research system using LangGraph + Ollama that performs multi-source web scraping, content analysis, and generates comprehensive PDF reports.

## Features

- **Multi-Source Search**: DuckDuckGo + Bing search engines
- **Content Scraping**: Extracts full content from top search results
- **Contradiction Detection**: AI-powered analysis of conflicting information
- **Iterative Research**: Review loop that requests more research if needed
- **Local LLM**: Uses Ollama (no API costs)
- **PDF Generation**: Creates formatted research reports

## Setup

1. **Install Ollama and pull model:**
   ```bash
   # Install from https://ollama.ai
   ollama pull llama3
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Usage

```bash
python test_working.py
```

Enter your research topic and the system will:
1. Generate targeted search queries
2. Search multiple sources (DuckDuckGo + Bing)
3. Scrape content from top results
4. Analyze for contradictions
5. Generate comprehensive report
6. Review and iterate if needed
7. Save PDF report

## Architecture

### Enhanced Research Workflow
```
Planner → Researcher → Analyzer → Writer → Reviewer
    ↑                                         ↓
    └─────────── (if needs improvement) ──────┘
```

### Key Components

- **Multi-Source Search**: Combines DuckDuckGo and Bing results
- **Content Scraping**: Extracts full text from relevant pages
- **Smart Analysis**: Detects contradictions and gaps
- **Iterative Improvement**: Reviews and refines research
- **Local Processing**: 100% free using Ollama

### Research State
- `topic`: Research subject
- `queries`: Generated search queries
- `search_results`: Search engine results
- `scraped_content`: Full page content
- `summaries`: Processed information
- `contradictions`: Detected conflicts
- `final_report`: Generated report
- `iteration`: Current research cycle

## Files

- `working_brain.py` - Enhanced LangGraph research workflow
- `test_working.py` - Main test script
- `requirements.txt` - Python dependencies

## Example Output

```
🧠 Enhanced Local Research System
📋 Features: Multi-source search, content scraping, contradiction detection
Research topic: artificial intelligence in healthcare
🔍 Researching: artificial intelligence in healthcare
🔍 Searching 7 queries...
  1/7: artificial intelligence in healthcare overview definition
  2/7: artificial intelligence in healthcare latest research 2024
  ...
✅ Found 18 results, scraped 5 pages
✅ Enhanced research completed!
📊 Sources analyzed: 11
🔍 Contradictions found: 2
📝 Report length: 2847 characters
🔄 Iterations: 1
📄 Report saved to: enhanced_research_report.pdf
```

## Advantages Over Paid APIs

- **Zero Cost**: No API fees
- **Privacy**: All processing local
- **Customizable**: Full control over search and analysis
- **Comprehensive**: Multi-source + content scraping
- **Iterative**: Self-improving through review cycles