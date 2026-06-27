import gzip
import json
import csv
import argparse
from datetime import datetime

def is_honeypot(candidate):
    # Check for impossible skills (expert with 0 duration)
    skills = candidate.get("skills", [])
    for skill in skills:
        if skill.get("proficiency") == "expert" and skill.get("duration_months", 1) == 0:
            return True
    
    # Check for impossible experience (e.g. job duration exceeds total candidate years of experience)
    total_yoe_months = candidate.get("profile", {}).get("years_of_experience", 0) * 12
    career = candidate.get("career_history", [])
    max_duration = 0
    for job in career:
        max_duration = max(max_duration, job.get("duration_months", 0))
    if max_duration > total_yoe_months and total_yoe_months > 0:
        return True
    
    return False

def compute_score(candidate):
    score = 0.0
    reasoning_parts = []
    
    profile = candidate.get("profile", {})
    career = candidate.get("career_history", [])
    skills = candidate.get("skills", [])
    signals = candidate.get("redrob_signals", {})
    
    # 1. Profile constraints
    yoe = profile.get("years_of_experience", 0)
    if yoe >= 5 and yoe <= 9:
        score += 30
        reasoning_parts.append(f"{yoe} years of experience matches the sweet spot")
    elif yoe > 9:
        score += 15
        reasoning_parts.append(f"Highly experienced ({yoe} years)")
    else:
        score += 5
        
    # Check for consulting firm traps vs product company
    consulting_firms = ["tcs", "infosys", "wipro", "accenture", "cognizant", "capgemini"]
    has_consulting = False
    has_product = False
    
    for job in career:
        comp = job.get("company", "").lower()
        if any(c in comp for c in consulting_firms):
            has_consulting = True
        else:
            has_product = True
            
    if has_consulting and not has_product:
        return 0.0, "Disqualified: Only consulting firm experience."
        
    if has_product:
        score += 20
        reasoning_parts.append("Strong product company background")
        
    # 2. Skill checks
    ai_skills_count = 0
    vector_db_found = False
    eval_framework_found = False
    
    vector_dbs = ["pinecone", "weaviate", "qdrant", "milvus", "opensearch", "elasticsearch", "faiss"]
    eval_metrics = ["ndcg", "mrr", "map", "a/b test", "ab test"]
    embeddings = ["sentence-transformers", "openai embeddings", "bge", "e5", "embedding", "retrieval"]
    
    for skill in skills:
        name = skill.get("name", "").lower()
        if "python" in name:
            score += 10
        if any(v in name for v in vector_dbs):
            vector_db_found = True
        if any(e in name for e in eval_metrics):
            eval_framework_found = True
        if any(e in name for e in embeddings):
            ai_skills_count += 1
            
    # Check career descriptions for the same keywords
    for job in career:
        desc = job.get("description", "").lower()
        title = job.get("title", "").lower()
        
        # Downweigh CV/speech/robotics primarily if no AI
        if "computer vision" in title or "robotics" in title:
            score -= 10
            
        if any(v in desc for v in vector_dbs):
            vector_db_found = True
        if any(e in desc for e in eval_metrics):
            eval_framework_found = True
        if any(e in desc for e in embeddings):
            ai_skills_count += 1
            
    if vector_db_found:
        score += 20
        reasoning_parts.append("shipped vector search")
    if eval_framework_found:
        score += 15
        reasoning_parts.append("familiar with eval metrics like NDCG/MRR")
        
    score += min(ai_skills_count * 5, 20) # Cap at 20
    
    # 3. Behavioral signals multiplier
    multiplier = 1.0
    
    response_rate = signals.get("recruiter_response_rate", 1.0)
    if response_rate < 0.1:
        multiplier *= 0.1
        reasoning_parts.append(f"poor response rate ({response_rate:.2f})")
    elif response_rate > 0.8:
        multiplier *= 1.2
        
    if not signals.get("open_to_work_flag", True):
        multiplier *= 0.8
        
    score *= multiplier
    
    if score > 0:
        if len(reasoning_parts) > 0:
            reasoning = "; ".join(reasoning_parts).capitalize() + "."
        else:
            reasoning = "Meets baseline requirements."
    else:
        reasoning = "Low match."
        
    return score, reasoning

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", default="resources/sample_candidates.json")
    parser.add_argument("--out", default="team_submission.csv")
    args = parser.parse_args()
    
    print(f"Reading candidates from {args.candidates}...")
    
    scored_candidates = []
    
    open_func = gzip.open if args.candidates.endswith('.gz') else open
    
    try:
        with open_func(args.candidates, "rt", encoding="utf-8") as f:
            if args.candidates.endswith('.json'):
                # Handle sample_candidates.json which is a JSON array
                data = json.load(f)
                for cand in data:
                    if is_honeypot(cand):
                        continue
                    score, reasoning = compute_score(cand)
                    if score > 0:
                        scored_candidates.append({
                            "candidate_id": cand["candidate_id"],
                            "score": score,
                            "reasoning": reasoning
                        })
            else:
                # Handle jsonl
                for line in f:
                    if not line.strip(): continue
                    cand = json.loads(line)
                    if is_honeypot(cand):
                        continue
                    score, reasoning = compute_score(cand)
                    if score > 0:
                        scored_candidates.append({
                            "candidate_id": cand["candidate_id"],
                            "score": score,
                            "reasoning": reasoning
                        })
    except FileNotFoundError:
        print(f"Error: Could not find {args.candidates}")
        return
        
    # Sort by score descending, break ties by candidate_id ascending
    scored_candidates.sort(key=lambda x: (-x["score"], x["candidate_id"]))
    
    # We must output exactly 100 rows, or pad if we have fewer in testing
    top_100 = scored_candidates[:100]
    
    print(f"Writing top {len(top_100)} candidates to {args.out}...")
    
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for rank, cand in enumerate(top_100, 1):
            writer.writerow([
                cand["candidate_id"],
                rank,
                round(cand["score"], 4),
                cand["reasoning"]
            ])
            
    print("Done!")

if __name__ == "__main__":
    main()
