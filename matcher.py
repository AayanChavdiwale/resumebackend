from functools import lru_cache
from sklearn.metrics.pairwise import cosine_similarity
from skill_extractor import ALIASES

@lru_cache(maxsize=1)
def get_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

def to_set(skills):
    return {ALIASES.get(s.strip(), s.strip()) for s in (skills or "").lower().split(",") if s.strip()}

def match_resume_to_jobs(resume_skills, jobs):
    if not jobs:
        return []
    mine = to_set(resume_skills)
    vectors = get_model().encode([resume_skills or ""] + [j.skills or "" for j in jobs])
    semantic = cosine_similarity(vectors[:1], vectors[1:])[0] if mine else [0] * len(jobs)
    results = []
    for job, sim in zip(jobs, semantic):
        need = to_set(job.skills)
        skill = len(mine & need) / len(need) * 100 if need else 0
        sem = max(0.0, float(sim) * 100)
        results.append({"job_id": job.id, "title": job.title, "description": job.description,
                        "score": round(0.7 * skill + 0.3 * sem, 2), "skill_score": round(skill, 2),
                        "semantic_score": round(sem, 2), "matched_skills": sorted(mine & need)})
    return sorted(results, key=lambda r: r["score"], reverse=True)
