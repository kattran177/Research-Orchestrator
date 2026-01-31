#!/usr/bin/env python3
from working_brain import build_enhanced_brain, LocalResearchState

def main():
    print("🧠 Enhanced Local Research System")
    print("📋 Features: Multi-source search, content scraping, contradiction detection")
    
    app = build_enhanced_brain()
    
    topic = input("Research topic: ").strip() or "artificial intelligence in healthcare"
    print(f"🔍 Researching: {topic}")
    
    state: LocalResearchState = {
        "topic": topic,
        "queries": [],
        "search_results": [],
        "scraped_content": [],
        "summaries": [],
        "contradictions": [],
        "final_report": "",
        "needs_review": False,
        "review_feedback": "",
        "iteration": 0,
        "complete": False
    }
    
    try:
        result = app.invoke(state, config={"configurable": {"thread_id": "enhanced-research"}})
        
        print("\n✅ Enhanced research completed!")
        print(f"📊 Sources analyzed: {len(result.get('summaries', []))}")
        print(f"🔍 Contradictions found: {len(result.get('contradictions', []))}")
        print(f"📝 Report length: {len(result.get('final_report', ''))} characters")
        print(f"🔄 Iterations: {result.get('iteration', 0) + 1}")
        print(f"📄 Report saved to: enhanced_research_report.pdf")
        
        if result.get('contradictions'):
            print("\n⚠️  Contradictions detected:")
            for contradiction in result['contradictions'][:3]:
                print(f"  • {contradiction}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()