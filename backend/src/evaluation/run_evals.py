import json
import os
import sys
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services.agent_pipeline import plan_and_solve
from evaluation.judge import evaluate_pipeline_run

def run_all_evals():
    dataset_path = os.path.join(os.path.dirname(__file__), 'eval_dataset.json')
    if not os.path.exists(dataset_path):
        print(f"Dataset not found at {dataset_path}")
        return
        
    with open(dataset_path, 'r', encoding='utf-8') as f:
        dataset = json.load(f)
        
    results = []
    
    print(f"Starting Phase 2 Evaluation of {len(dataset)} test cases...\n")
    
    for i, case in enumerate(dataset):
        print(f"=======================================================")
        print(f"[{i+1}/{len(dataset)}] Evaluating Theme: {case['theme']}")
        print(f"URL: {case['url']}")
        print(f"=======================================================")
        
        try:
            # 1. Run Pipeline and get trace
            trace = plan_and_solve(case['url'], verbose=False, return_trace=True)
            
            # 2. Run Judge
            print("\n[Judge] Analyzing multimodal trace and grading performance...")
            evaluation = evaluate_pipeline_run(
                target_concepts=case['expected_concepts'],
                web_documents=trace['web_documents'],
                final_explanation=trace['explanation'],
                original_post_text=trace.get('original_post_text', ''),
                original_image_url=trace.get('original_image_url', None)
            )
            
            # 3. Store result
            case_result = {
                "id": case["id"],
                "theme": case["theme"],
                "url": case["url"],
                "expected_concepts": case["expected_concepts"],
                "final_explanation_generated": trace['explanation'],
                "evaluation": evaluation
            }
            results.append(case_result)
            
            # Print quick summary
            recall_score = sum(evaluation.get('retrieval_recall_hits', []))
            recall_total = len(evaluation.get('retrieval_recall_hits', []))
            
            coverage_score = sum(evaluation.get('explanation_coverage_hits', []))
            coverage_total = len(evaluation.get('explanation_coverage_hits', []))
            
            bullets = evaluation.get('bullet_analytics', {})
            has_cit = bullets.get('has_citations', 0)
            no_halluc = bullets.get('no_hallucinated_links', 0)
            
            print(f"  -> Recall Score: {recall_score}/{recall_total}")
            print(f"  -> Coverage Score: {coverage_score}/{coverage_total}")
            print(f"  -> Citations included: {'Yes' if has_cit else 'No'} | Real links: {'Yes' if no_halluc else 'No'}\n")
            
            # Small delay to avoid aggressive rate limits on API
            time.sleep(2)
            
        except Exception as e:
            print(f"  -> Error evaluating {case['id']}: {e}\n")
            
    # Final Aggregation
    total_recall_hits = 0
    total_recall_possible = 0
    total_coverage_hits = 0
    total_coverage_possible = 0
    total_precision_hits = 0
    total_precision_possible = 0
    total_valid_citations = 0
    
    for r in results:
        ev = r['evaluation']
        total_recall_hits += sum(ev.get('retrieval_recall_hits', []))
        total_recall_possible += len(ev.get('retrieval_recall_hits', []))
        
        total_coverage_hits += sum(ev.get('explanation_coverage_hits', []))
        total_coverage_possible += len(ev.get('explanation_coverage_hits', []))
        
        total_precision_hits += sum(ev.get('retrieval_precision_hits', []))
        total_precision_possible += len(ev.get('retrieval_precision_hits', []))
        
        if ev.get('bullet_analytics', {}).get('has_citations', 0) == 1 and ev.get('bullet_analytics', {}).get('no_hallucinated_links', 0) == 1:
            total_valid_citations += 1

    summary = {
        "average_recall_percent": round((total_recall_hits / total_recall_possible * 100) if total_recall_possible else 0, 2),
        "average_precision_percent": round((total_precision_hits / total_precision_possible * 100) if total_precision_possible else 0, 2),
        "average_coverage_percent": round((total_coverage_hits / total_coverage_possible * 100) if total_coverage_possible else 0, 2),
        "tests_with_valid_citations": f"{total_valid_citations}/{len(results)}"
    }
    
    print("\n====== GLOBAL EVALUATION SUMMARY ======")
    print(f"Average Retrieval Recall: {summary['average_recall_percent']}%")
    print(f"Average Retrieval Precision: {summary['average_precision_percent']}%")
    print(f"Average Explanation Coverage: {summary['average_coverage_percent']}%")
    print(f"Tests with Valid Citations: {summary['tests_with_valid_citations']}")
    print("=======================================")
    
    # Save final report
    report_data = {
        "summary": summary,
        "test_cases": results
    }
    
    report_path = os.path.join(os.path.dirname(__file__), 'eval_report.json')
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report_data, f, indent=4)
        
    print(f"\n[DONE] Evaluation complete! Full detailed report saved to: {report_path}")

if __name__ == "__main__":
    run_all_evals()
