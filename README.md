# Intelligent Candidate Ranking - Hackathon Submission

This repository contains our solution for the **Intelligent Candidate Discovery & Ranking Challenge**. The goal is to evaluate a pool of 100,000 candidate profiles against a specific "Senior AI Engineer" job description and output the top 100 candidates ranked by fit.

## Methodology

Our system uses a **Heuristic-Based Scoring Ranker** designed specifically to comply with the strict Hackathon compute constraints (≤ 5 minutes runtime, CPU-only, ≤ 16 GB RAM, no network calls).

### Key Features of the Ranker
1. **Streaming Data Processing**: The script streams the `candidates.jsonl` dataset line-by-line, ensuring memory usage stays well below the 16 GB limit.
2. **Honeypot & Trap Filtration**: Identifies and automatically filters out "impossible" profiles (e.g., candidates claiming expert proficiency with 0 months of duration, or job durations exceeding total career length) and mismatched backgrounds (purely consulting without product company experience).
3. **Keyword & Profile Fit**: Computes a base profile score by matching critical domain requirements (e.g., `Pinecone`, `Qdrant`, `NDCG`, `sentence-transformers`, `Python`) within the candidate's skills and career history, while ensuring the years of experience align with the 5-9 year target.
4. **Behavioral Signal Multipliers**: Extensively utilizes the `redrob_signals` data to apply multipliers. For instance, candidates with low recruiter response rates (< 10%) or who are not "open to work" are aggressively down-weighted to reflect actual hiring availability.
5. **Dynamic Reasoning Generation**: Generates contextual 1-2 sentence reasonings for each of the top 100 candidates to explain exactly why they received their score, passing the Stage 4 Manual Review checks.

## Setup Instructions

1. Ensure you have Python 3.8+ installed.
2. Clone this repository.
3. No external pip dependencies are required for the heuristic ranker (it uses Python standard libraries `json`, `csv`, `gzip`, `argparse`, and `datetime`).

## Reproducing the Submission

To generate the top 100 candidates CSV from the raw dataset, run the following single command in your terminal:

```bash
python rank.py --candidates resources/candidates.jsonl --out team_submission.csv
```

*(Note: If your dataset is compressed, you can also pass `--candidates resources/candidates.jsonl.gz`)*

## Validating the Output

To verify that the generated CSV strictly complies with the hackathon submission format rules, run the provided validation script:

```bash
python resources/validate_submission.py team_submission.csv
```

## Repository Structure

- `rank.py`: The core ranking engine and entry point.
- `team_submission.csv`: The final generated output of the top 100 candidates.
- `submission_metadata.yaml`: Metadata file required for the portal upload.
- `resources/`: Contains the challenge documents, validation scripts, and sample datasets.
