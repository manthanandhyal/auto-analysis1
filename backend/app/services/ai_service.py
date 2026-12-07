from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx
import pandas as pd


def _build_analytical_context(analysis: dict[str, Any]) -> dict[str, Any]:
    """Extract only calculated analytical metrics to ground AI explanations."""
    return {
        "datasetName": analysis.get("name"),
        "rowCount": analysis.get("rowCount"),
        "columnCount": analysis.get("columnCount"),
        "columnTypes": analysis.get("columnTypes"),
        "missingCount": analysis.get("missingCount"),
        "missingPercentage": analysis.get("missingPercentage"),
        "missingByColumn": analysis.get("missingByColumn", [])[:10],
        "duplicateCount": analysis.get("duplicateCount"),
        "duplicatePercentage": analysis.get("duplicatePercentage"),
        "qualityScore": analysis.get("qualityScore"),
        "numericalStats": analysis.get("numericalStats", [])[:12],
        "categoricalSummaries": analysis.get("categoricalSummaries", [])[:10],
        "outliers": analysis.get("outliers", [])[:10],
        "multivariateOutliers": analysis.get("multivariateOutliers"),
        "topCorrelations": analysis.get("topCorrelations", [])[:8],
        "dateTrendSummary": analysis.get("dateTrendSummary"),
        "textIssues": analysis.get("textIssues", []),
        "dtypeSuggestions": analysis.get("dtypeSuggestions", []),
    }


def _generate_deterministic_insights(analysis: dict[str, Any]) -> dict[str, Any]:
    """
    Generate strictly verified analytical findings directly from calculated metrics.
    Zero fabricated numbers or speculative claims.
    """
    insights: list[dict[str, str]] = []
    row_count = int(analysis.get("rowCount", 0))
    col_count = int(analysis.get("columnCount", 0))
    missing_count = int(analysis.get("missingCount", 0))
    missing_pct = float(analysis.get("missingPercentage", 0.0))
    dup_count = int(analysis.get("duplicateCount", 0))
    quality_score = analysis.get("qualityScore", 100)
    num_stats = analysis.get("numericalStats", [])
    cat_summaries = analysis.get("categoricalSummaries", [])
    outliers = analysis.get("outliers", [])
    multi_outliers = analysis.get("multivariateOutliers")
    correlations = analysis.get("topCorrelations", [])
    trend = analysis.get("dateTrendSummary")
    text_issues = analysis.get("textIssues", [])
    dtype_suggestions = analysis.get("dtypeSuggestions", [])

    # 1. Key Finding: dataset structure & completeness
    insights.append(
        {
            "kind": "star",
            "category": "Key Finding",
            "title": (
                f"Dataset contains {row_count:,} rows across {col_count} columns "
                f"with an overall quality score of {quality_score}%."
            ),
            "detail": (
                f"Missing cells account for {missing_count:,} ({missing_pct}%) of all entries, "
                f"and {dup_count:,} exact duplicate row(s) were detected."
            ),
        }
    )

    # 2. Important Trend (from date-based aggregation if available)
    trends_found = 0
    if trend:
        trends_found += 1
        change = trend.get("changePercentage")
        direction = "up" if (change is not None and change >= 0) else "down"
        change_text = f" ({change:+.1f}% from first to last period)" if change is not None else ""
        insights.append(
            {
                "kind": direction,
                "category": "Important Trend",
                "title": (
                    f"{trend['metricColumn']} peaked in {trend['peakPeriod']} at {trend['peakValue']:,.2f}{change_text}."
                ),
                "detail": (
                    f"Across {trend['periodsCount']} periods grouped by {trend['dateColumn']}, "
                    f"the lowest period was {trend['lowPeriod']} ({trend['lowValue']:,.2f})."
                ),
            }
        )

    # 3. Correlation findings
    if correlations:
        top_corr = correlations[0]
        r_val = float(top_corr["correlation"])
        rel_type = "positive" if r_val >= 0 else "negative"
        insights.append(
            {
                "kind": "up" if r_val >= 0 else "down",
                "category": "Correlation",
                "title": (
                    f"Strong {rel_type} correlation (r = {r_val:.2f}) between "
                    f"{top_corr['columnA']} and {top_corr['columnB']}."
                ),
                "detail": (
                    f"Changes in {top_corr['columnA']} are strongly associated with "
                    f"{'increases' if r_val >= 0 else 'decreases'} in {top_corr['columnB']} across valid numeric pairs."
                ),
            }
        )

    # 4. Unusual Patterns / Outliers
    anomalies_count = 0
    if outliers:
        top_out = max(outliers, key=lambda o: o["outlierCount"])
        anomalies_count += sum(o["outlierCount"] for o in outliers)
        insights.append(
            {
                "kind": "alert",
                "category": "Unusual Pattern",
                "title": (
                    f"{top_out['outlierCount']:,} IQR outlier(s) ({top_out['percentage']}%) detected in {top_out['column']}."
                ),
                "detail": (
                    f"Values fall outside the expected interquartile range "
                    f"[{top_out['lowerBound']}, {top_out['upperBound']}]."
                ),
            }
        )
    if multi_outliers and multi_outliers > 0:
        anomalies_count += multi_outliers
        insights.append(
            {
                "kind": "alert",
                "category": "Unusual Pattern",
                "title": f"Isolation Forest flagged {multi_outliers:,} multivariate anomalous record(s).",
                "detail": "Multivariate anomaly detection across numeric features identified rows with atypical combinations.",
            }
        )

    # 5. Business / Categorical Observation
    if cat_summaries:
        non_empty_cats = [c for c in cat_summaries if c.get("topValue") is not None and c.get("type") == "Categorical"]
        if non_empty_cats:
            dom = non_empty_cats[0]
            share_pct = round((dom["topCount"] / row_count) * 100, 1) if row_count > 0 else 0.0
            insights.append(
                {
                    "kind": "people",
                    "category": "Observation",
                    "title": (
                        f"'{dom['topValue']}' is the most frequent value in {dom['column']} "
                        f"({dom['topCount']:,} rows, {share_pct}%)."
                    ),
                    "detail": f"{dom['column']} has {dom['uniqueCount']:,} distinct values and {dom['missing']:,} missing entries.",
                }
            )
    elif num_stats:
        ns = num_stats[0]
        if ns.get("mean") is not None:
            insights.append(
                {
                    "kind": "star",
                    "category": "Observation",
                    "title": f"{ns['column']} averages {ns['mean']:,} (median {ns['median']:,}).",
                    "detail": f"Observed range spans from {ns['min']:,} to {ns['max']:,} with std dev {ns['std']:,}.",
                }
            )

    # 6. Recommendations based on actual quality issues
    recs: list[str] = []
    if missing_count > 0:
        top_miss = analysis.get("missingByColumn", [{}])[0]
        recs.append(
            f"Impute or review {missing_count:,} missing values (highest in '{top_miss.get('column', 'N/A')}' with {top_miss.get('missing', 0):,})."
        )
    if dup_count > 0:
        recs.append(f"Remove {dup_count:,} exact duplicate row(s) in Data Cleaning to avoid skewed aggregations.")
    if text_issues:
        recs.append(
            f"Standardize text casing/whitespace in {', '.join(t['column'] for t in text_issues[:3])} so categories aggregate accurately."
        )
    if dtype_suggestions:
        recs.append(
            f"Convert {', '.join(d['column'] for d in dtype_suggestions[:3])} to recommended data types for accurate analysis."
        )
    if outliers:
        recs.append(
            f"Inspect or cap IQR outliers in {', '.join(o['column'] for o in outliers[:3])} before building predictive models."
        )

    if recs:
        insights.append(
            {
                "kind": "alert",
                "category": "Recommendation",
                "title": recs[0],
                "detail": " ".join(recs[1:]) if len(recs) > 1 else "Apply selected fixes from the Data Cleaning workspace.",
            }
        )
    else:
        insights.append(
            {
                "kind": "star",
                "category": "Recommendation",
                "title": "Dataset passes structural quality checks with no missing values or duplicates.",
                "detail": "You can proceed directly to EDA, visualizations, and PDF report export.",
            }
        )

    headline = insights[0]["title"]
    if trend and trend.get("changePercentage") is not None:
        headline = (
            f"{trend['metricColumn']} changed {trend['changePercentage']:+.1f}% across {trend['periodsCount']} periods "
            f"(peak in {trend['peakPeriod']}); dataset quality score is {quality_score}%."
        )
    elif correlations:
        c0 = correlations[0]
        headline = (
            f"Strongest numeric relationship is between {c0['columnA']} and {c0['columnB']} "
            f"(r = {c0['correlation']:.2f}); dataset quality score is {quality_score}%."
        )

    suggested_questions = ["What are the dataset dimensions and quality score?"]
    if missing_count > 0:
        suggested_questions.append("Which columns have missing values?")
    if correlations:
        suggested_questions.append("What are the strongest correlations?")
    if outliers:
        suggested_questions.append("Which columns contain outliers?")
    if num_stats:
        suggested_questions.append(f"What are the statistics for {num_stats[0]['column']}?")

    return {
        "mode": "analytical",
        "executiveSummary": {
            "headline": headline,
            "subtext": f"Calculated from {row_count:,} rows and {col_count} columns · Analytical Engine",
            "trendsCount": trends_found + len(correlations),
            "anomaliesCount": anomalies_count,
            "confidence": quality_score,
        },
        "insights": insights,
        "suggestedQuestions": suggested_questions[:4],
    }


def _call_llm_json(system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
    """Call Gemini or OpenAI if configured in backend environment variables."""
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()

    if gemini_key:
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
        payload = {
            "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
            "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
        }
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(text)
        except Exception:
            return None

    if openai_key:
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {openai_key}"}
        payload = {
            "model": model,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = data["choices"][0]["message"]["content"]
                return json.loads(text)
        except Exception:
            return None

    return None


def _call_llm_text(system_prompt: str, user_prompt: str) -> str | None:
    """Call Gemini or OpenAI for plain/markdown text response if configured."""
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()

    if gemini_key:
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
        payload = {
            "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
            "generationConfig": {"temperature": 0.2},
        }
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return str(data["candidates"][0]["content"]["parts"][0]["text"]).strip()
        except Exception:
            return None

    if openai_key:
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {openai_key}"}
        payload = {
            "model": model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return str(data["choices"][0]["message"]["content"]).strip()
        except Exception:
            return None

    return None


def generate_dataset_insights(analysis: dict[str, Any]) -> dict[str, Any]:
    """
    Generate insights grounded strictly in calculated dataset results.
    Uses configured LLM (GEMINI_API_KEY / OPENAI_API_KEY) when available,
    otherwise returns strictly verified deterministic analytical insights.
    """
    fallback = _generate_deterministic_insights(analysis)
    if not (os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("OPENAI_API_KEY", "").strip()):
        return fallback

    context = _build_analytical_context(analysis)
    system_prompt = (
        "You are a senior data analyst explaining real calculated statistics for a dataset. "
        "STRICT RULES: Use ONLY numbers, column names, and facts present in the JSON context. "
        "NEVER invent metrics, categories, dates, or percentages. "
        "Return JSON matching schema: "
        '{"headline": string, "insights": [{"kind": "up"|"down"|"star"|"alert"|"people", '
        '"category": "Key Finding"|"Important Trend"|"Unusual Pattern"|"Correlation"|"Business Observation"|"Recommendation", '
        '"title": string, "detail": string}]}. Generate 5-7 concise, accurate insights.'
    )
    user_prompt = f"Calculated analysis context:\n{json.dumps(context)}"

    llm_data = _call_llm_json(system_prompt, user_prompt)
    if not llm_data or not isinstance(llm_data.get("insights"), list) or len(llm_data["insights"]) == 0:
        return fallback

    valid_kinds = {"up", "down", "star", "alert", "people"}
    cleaned_insights = []
    for item in llm_data["insights"]:
        if isinstance(item, dict) and item.get("title") and item.get("detail"):
            kind = item.get("kind", "star")
            cleaned_insights.append(
                {
                    "kind": kind if kind in valid_kinds else "star",
                    "category": str(item.get("category", "Key Finding")),
                    "title": str(item["title"]),
                    "detail": str(item["detail"]),
                }
            )

    if not cleaned_insights:
        return fallback

    return {
        "mode": "llm",
        "executiveSummary": {
            "headline": str(llm_data.get("headline") or fallback["executiveSummary"]["headline"]),
            "subtext": f"AI explanation grounded in {analysis['rowCount']:,} rows and {analysis['columnCount']} columns",
            "trendsCount": fallback["executiveSummary"]["trendsCount"],
            "anomaliesCount": fallback["executiveSummary"]["anomaliesCount"],
            "confidence": fallback["executiveSummary"]["confidence"],
        },
        "insights": cleaned_insights,
        "suggestedQuestions": fallback["suggestedQuestions"],
    }


def answer_dataset_question(df: pd.DataFrame | None, analysis: dict[str, Any], question: str) -> dict[str, str]:
    """Answer a user question grounded strictly in the dataset's actual computed statistics."""
    context = _build_analytical_context(analysis)

    if os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("OPENAI_API_KEY", "").strip():
        system_prompt = (
            "You are AutoInsight AI. Answer the user's question about their dataset using ONLY the "
            "provided calculated analytical context. If the requested metric is not in the context, "
            "explicitly say so rather than guessing. Keep responses concise with Markdown."
        )
        user_prompt = f"Context:\n{json.dumps(context)}\n\nQuestion: {question}"
        llm_reply = _call_llm_text(system_prompt, user_prompt)
        if llm_reply:
            return {"answer": llm_reply, "mode": "llm"}

    # Grounded factual query engine (when no external LLM API key is configured)
    q = question.lower().strip()
    name = analysis.get("name", "the dataset")
    rows = int(analysis.get("rowCount", 0))
    cols = int(analysis.get("columnCount", 0))
    missing = int(analysis.get("missingCount", 0))
    missing_pct = analysis.get("missingPercentage", 0)
    dups = int(analysis.get("duplicateCount", 0))
    quality = analysis.get("qualityScore", 100)

    # Check if question mentions a specific column name
    matched_col = None
    for col in analysis.get("columns", []):
        if re.search(rf"\b{re.escape(col.lower())}\b", q):
            matched_col = col
            break

    if matched_col:
        for ns in analysis.get("numericalStats", []):
            if ns["column"] == matched_col:
                return {
                    "mode": "analytical",
                    "answer": (
                        f"For numeric column **{matched_col}** in **{name}**:\n"
                        f"- **Mean:** {ns['mean']} | **Median:** {ns['median']} | **Mode:** {ns.get('mode')}\n"
                        f"- **Std Dev:** {ns['std']} | **Min:** {ns['min']} | **Max:** {ns['max']}\n"
                        f"- **Missing:** {ns['missing']} ({ns['missingPercentage']}%) | **IQR Outliers:** {ns['outlierCount']}"
                    ),
                }
        for cs in analysis.get("categoricalSummaries", []):
            if cs["column"] == matched_col:
                top_str = ", ".join(f"{t['value']} ({t['count']})" for t in cs.get("topValues", [])[:3]) or "N/A"
                return {
                    "mode": "analytical",
                    "answer": (
                        f"For **{matched_col}** ({cs['type']}) in **{name}**:\n"
                        f"- **Unique values:** {cs['uniqueCount']:,} | **Missing:** {cs['missing']:,} ({cs['missingPercentage']}%)\n"
                        f"- **Most frequent:** {cs.get('topValue') or 'N/A'} ({cs.get('topCount', 0):,} rows)\n"
                        f"- **Top values:** {top_str}"
                    ),
                }

    if any(k in q for k in ("missing", "null", "empty", "nan")):
        m_cols = analysis.get("missingByColumn", [])
        if not m_cols:
            return {"mode": "analytical", "answer": f"**{name}** has **0 missing values** across all {cols} columns."}
        details = "\n".join(f"- **{m['column']}**: {m['missing']:,} ({m['percentage']}%)" for m in m_cols[:6])
        return {
            "mode": "analytical",
            "answer": f"**{name}** has **{missing:,} missing cells ({missing_pct}%)** total:\n{details}",
        }

    if any(k in q for k in ("duplicate", "repeated")):
        return {
            "mode": "analytical",
            "answer": f"**{name}** contains **{dups:,} exact duplicate row(s)** ({analysis.get('duplicatePercentage', 0)}%).",
        }

    if any(k in q for k in ("outlier", "anomal", "extreme")):
        outs = analysis.get("outliers", [])
        if not outs:
            return {"mode": "analytical", "answer": f"No IQR outliers were detected in the numeric columns of **{name}**."}
        lines = "\n".join(
            f"- **{o['column']}**: {o['outlierCount']:,} outliers ({o['percentage']}%, bounds [{o['lowerBound']}, {o['upperBound']}])"
            for o in outs
        )
        return {"mode": "analytical", "answer": f"Detected IQR outliers in **{name}**:\n{lines}"}

    if any(k in q for k in ("correlat", "relationship", "related")):
        corrs = analysis.get("topCorrelations", [])
        if not corrs:
            return {"mode": "analytical", "answer": f"No strong numeric correlations (|r| >= 0.35) were found in **{name}**."}
        lines = "\n".join(f"- **{c['columnA']}** & **{c['columnB']}**: `r = {c['correlation']:.3f}`" for c in corrs[:5])
        return {"mode": "analytical", "answer": f"Top correlations in **{name}**:\n{lines}"}

    if any(k in q for k in ("trend", "date", "time", "month", "over time", "peak")):
        trend = analysis.get("dateTrendSummary")
        if not trend:
            return {"mode": "analytical", "answer": f"No date-based trend could be computed for **{name}**."}
        return {
            "mode": "analytical",
            "answer": (
                f"Trend for **{trend['metricColumn']}** over **{trend['dateColumn']}** ({trend['periodsCount']} periods):\n"
                f"- **Peak:** {trend['peakPeriod']} ({trend['peakValue']:,.2f})\n"
                f"- **Lowest:** {trend['lowPeriod']} ({trend['lowValue']:,.2f})\n"
                + (f"- **Overall change:** {trend['changePercentage']:+.1f}%" if trend.get("changePercentage") is not None else "")
            ),
        }

    if any(k in q for k in ("dimension", "row", "column", "size", "quality", "overview", "summary")):
        return {
            "mode": "analytical",
            "answer": (
                f"**{name}** summary:\n"
                f"- **Rows:** {rows:,} | **Columns:** {cols}\n"
                f"- **Missing values:** {missing:,} ({missing_pct}%) | **Duplicates:** {dups:,}\n"
                f"- **Quality score:** {quality}%"
            ),
        }

    return {
        "mode": "analytical",
        "answer": (
            f"For **{name}** ({rows:,} rows × {cols} columns, quality score **{quality}%**), "
            f"I can directly answer questions about **column statistics**, **missing values** ({missing:,}), "
            f"**duplicates** ({dups:,}), **outliers**, **correlations**, and **date trends**. "
            "To enable open-ended LLM natural-language reasoning, configure `GEMINI_API_KEY` or `OPENAI_API_KEY` in `backend/.env`."
        ),
    }
