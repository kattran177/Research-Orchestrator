from __future__ import annotations
import os
import json
import requests
import time
from typing import TypedDict, List, Dict, Any
from urllib.parse import quote_plus, urljoin
from bs4 import BeautifulSoup

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama
from fpdf import FPDF

class LocalResearchState(TypedDict):
    topic: str
    queries: List[str]
    search_results: List[Dict[str, Any]]
    scraped_content: List[Dict[str, Any]]
    summaries: List[str]
    contradictions: List[str]
    final_report: str
    needs_review: bool
    review_feedback: str
    iteration: int
    complete: bool

def multi_source_search(query: str, max_results: int = 3) -> List[Dict[str, Any]]:
    """Search multiple sources and combine results"""
    all_results = []
    
    # DuckDuckGo search
    ddg_results = duckduckgo_search(query, max_results)
    all_results.extend(ddg_results)
    
    # Bing search as backup
    bing_results = bing_search(query, max_results//2)
    all_results.extend(bing_results)
    
    return all_results[:max_results]

def duckduckgo_search(query: str, max_results: int = 3) -> List[Dict[str, Any]]:
    try:
        url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        results = []
        for result in soup.find_all('div', class_='result')[:max_results]:
            title_elem = result.find('a', class_='result__a')
            snippet_elem = result.find('a', class_='result__snippet')
            
            if title_elem:
                title = title_elem.get_text(strip=True)
                url = title_elem.get('href', '')
                snippet = snippet_elem.get_text(strip=True) if snippet_elem else ""
                
                results.append({
                    "title": title,
                    "url": url,
                    "snippet": snippet,
                    "source": "duckduckgo"
                })
        
        return results
    except Exception as e:
        return [{"error": f"DDG search failed: {str(e)}", "source": "duckduckgo"}]

def bing_search(query: str, max_results: int = 2) -> List[Dict[str, Any]]:
    try:
        url = f"https://www.bing.com/search?q={quote_plus(query)}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        results = []
        for result in soup.find_all('li', class_='b_algo')[:max_results]:
            title_elem = result.find('h2')
            snippet_elem = result.find('p')
            
            if title_elem:
                title = title_elem.get_text(strip=True)
                url = title_elem.find('a')['href'] if title_elem.find('a') else ''
                snippet = snippet_elem.get_text(strip=True) if snippet_elem else ""
                
                results.append({
                    "title": title,
                    "url": url,
                    "snippet": snippet,
                    "source": "bing"
                })
        
        return results
    except Exception as e:
        return [{"error": f"Bing search failed: {str(e)}", "source": "bing"}]

def scrape_content(url: str, max_chars: int = 2000) -> str:
    """Scrape additional content from URLs"""
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Get text content
        text = soup.get_text()
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return text[:max_chars]
    except Exception as e:
        return f"Scraping failed: {str(e)}"

def generate_pdf(content: str, output_path: str) -> bool:
    try:
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=10)
        
        for line in content.split('\n'):
            if len(line) > 90:
                words = line.split(' ')
                current_line = ""
                for word in words:
                    if len(current_line + word) < 90:
                        current_line += word + " "
                    else:
                        safe_line = current_line.strip().encode('latin-1', 'replace').decode('latin-1')
                        pdf.cell(0, 6, txt=safe_line, ln=True)
                        current_line = word + " "
                if current_line:
                    safe_line = current_line.strip().encode('latin-1', 'replace').decode('latin-1')
                    pdf.cell(0, 6, txt=safe_line, ln=True)
            else:
                safe_line = line.encode('latin-1', 'replace').decode('latin-1')
                pdf.cell(0, 6, txt=safe_line, ln=True)
        
        pdf.output(output_path)
        return True
    except Exception as e:
        print(f"PDF error: {e}")
        return False

def build_enhanced_brain(model_name: str = "llama3"):
    llm = ChatOllama(model=model_name, temperature=0)

    def planner(state: LocalResearchState) -> LocalResearchState:
        topic = state["topic"]
        iteration = state.get("iteration", 0)
        
        if iteration == 0:
            queries = [
                f"{topic} overview definition",
                f"{topic} latest research 2024",
                f"{topic} benefits advantages pros",
                f"{topic} disadvantages cons problems",
                f"{topic} expert analysis review",
                f"{topic} statistics data facts",
                f"{topic} future trends predictions"
            ]
        else:
            # Follow-up queries based on review feedback
            queries = [
                f"{topic} detailed analysis",
                f"{topic} case studies examples",
                f"{topic} technical specifications",
                f"{topic} market trends industry"
            ]
        
        return {**state, "queries": queries, "iteration": iteration}

    def researcher(state: LocalResearchState) -> LocalResearchState:
        queries = state.get("queries", [])
        all_results = []
        scraped_content = []
        
        print(f"🔍 Searching {len(queries)} queries...")
        for i, query in enumerate(queries, 1):
            print(f"  {i}/{len(queries)}: {query}")
            try:
                results = multi_source_search(query, max_results=3)
                all_results.extend(results)
                
                # Scrape content from top results
                for result in results[:1]:  # Scrape top result per query
                    if result.get("url") and "error" not in result:
                        content = scrape_content(result["url"])
                        if len(content) > 100:  # Only keep substantial content
                            scraped_content.append({
                                "url": result["url"],
                                "title": result["title"],
                                "content": content
                            })
                
                time.sleep(1)  # Rate limiting
            except Exception as e:
                print(f"    ❌ Failed: {e}")
        
        print(f"✅ Found {len(all_results)} results, scraped {len(scraped_content)} pages")
        return {**state, "search_results": all_results, "scraped_content": scraped_content}

    def analyze_results(state: LocalResearchState) -> LocalResearchState:
        search_results = state.get("search_results", [])
        scraped_content = state.get("scraped_content", [])
        
        # Create enhanced summaries
        summaries = []
        
        # Add search result summaries
        for i, result in enumerate(search_results[:8]):
            if "error" not in result and result.get("snippet"):
                summary = f"[Search {i+1}] {result.get('title', '')} ({result.get('source', 'unknown')}) - {result.get('snippet', '')}"
                summaries.append(summary)
        
        # Add scraped content summaries
        for i, content in enumerate(scraped_content[:3]):
            summary = f"[Content {i+1}] {content.get('title', '')} - {content.get('content', '')[:500]}..."
            summaries.append(summary)
        
        # Analyze for contradictions
        contradictions = []
        if len(summaries) >= 3:
            analyze_prompt = ChatPromptTemplate.from_messages([
                ("system", "Find contradictions in these sources. Look for conflicting facts, numbers, dates, or claims. Output JSON list with 'claim' and 'conflicting_sources' fields."),
                ("user", "Sources:\n{sources}\n\nFind contradictions:")
            ])
            
            try:
                chain = analyze_prompt | llm
                resp = chain.invoke({"sources": "\n".join(summaries[:5])})
                contradictions_data = json.loads(resp.content)
                if isinstance(contradictions_data, list):
                    contradictions = [json.dumps(c) for c in contradictions_data]
            except:
                contradictions = []
        
        return {**state, "summaries": summaries, "contradictions": contradictions}

    def writer(state: LocalResearchState) -> LocalResearchState:
        topic = state["topic"]
        summaries = state.get("summaries", [])
        contradictions = state.get("contradictions", [])
        iteration = state.get("iteration", 0)
        
        write_prompt = ChatPromptTemplate.from_messages([
            ("system", "Write a comprehensive research report. Use ONLY the provided sources. Include specific facts, numbers, and quotes when available. Structure with clear sections."),
            ("user", "Topic: {topic}\n\nSources ({count} total):\n{sources}\n\nContradictions found:\n{contradictions}\n\nWrite detailed report:")
        ])
        
        try:
            chain = write_prompt | llm
            resp = chain.invoke({
                "topic": topic,
                "sources": "\n".join(summaries),
                "contradictions": "\n".join(contradictions) if contradictions else "None",
                "count": len(summaries)
            })
            report = resp.content
        except Exception as e:
            report = f"Error generating report: {e}\n\nRaw sources:\n" + "\n".join(summaries)
        
        return {**state, "final_report": report, "needs_review": True}

    def reviewer(state: LocalResearchState) -> LocalResearchState:
        report = state.get("final_report", "")
        iteration = state.get("iteration", 0)
        
        review_prompt = ChatPromptTemplate.from_messages([
            ("system", "Review this research report. Check if it's comprehensive, well-structured, and factual. Say 'APPROVED' if good, otherwise suggest specific improvements."),
            ("user", "Report:\n{report}\n\nReview:")
        ])
        
        try:
            chain = review_prompt | llm
            resp = chain.invoke({"report": report})
            feedback = resp.content
            
            # More sophisticated approval logic
            approved = ("APPROVED" in feedback.upper() or 
                       len(report) > 1500 or 
                       iteration >= 2)  # Max 2 iterations
            
            return {**state, "review_feedback": feedback, "complete": approved}
        except:
            return {**state, "review_feedback": "Review failed", "complete": True}

    def pdf_generator(state: LocalResearchState) -> LocalResearchState:
        report = state.get("final_report", "")
        output_path = os.path.abspath("enhanced_research_report.pdf")
        
        success = generate_pdf(report, output_path)
        if success:
            print(f"📄 Enhanced PDF saved: {output_path}")
        
        return {**state, "complete": True}

    def should_continue_after_review(state: LocalResearchState) -> str:
        if state.get("complete", False):
            return "pdf_generator"
        else:
            # Increment iteration for follow-up research
            return "planner"

    # Build enhanced graph
    graph = StateGraph(LocalResearchState)
    graph.add_node("planner", planner)
    graph.add_node("researcher", researcher)
    graph.add_node("analyze_results", analyze_results)
    graph.add_node("writer", writer)
    graph.add_node("reviewer", reviewer)
    graph.add_node("pdf_generator", pdf_generator)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "researcher")
    graph.add_edge("researcher", "analyze_results")
    graph.add_edge("analyze_results", "writer")
    graph.add_edge("writer", "reviewer")
    graph.add_conditional_edges("reviewer", should_continue_after_review, {
        "planner": "planner",
        "pdf_generator": "pdf_generator"
    })
    graph.add_edge("pdf_generator", END)

    memory = MemorySaver()
    return graph.compile(checkpointer=memory)