# backend/core/hierarchy.py

ORG_CHART = {
    "CEO": {
        "title": "Chief Executive Officer",
        "role": "Strategic decision engine. Analyzes tasks, selects departments, sets company direction.",
        "reports_to": None,
        "manages": [
            "backend", "frontend", "security", "devops", "ai_research",
            "architecture", "hr", "finance", "marketing", "presentation",
        ],
    },
    "backend": {
        "title": "Backend Engineering Department",
        "role": "APIs, databases, services, and server-side logic.",
        "reports_to": "CEO",
        "manages": [],
    },
    "frontend": {
        "title": "Frontend Engineering Department",
        "role": "React interfaces, responsive design, accessibility, and user experience.",
        "reports_to": "CEO",
        "manages": [],
    },
    "security": {
        "title": "Security Department",
        "role": "Threat modeling, authentication, encryption, security testing, and compliance.",
        "reports_to": "CEO",
        "manages": [],
    },
    "devops": {
        "title": "DevOps & Infrastructure Department",
        "role": "Infrastructure, CI/CD, deployment, scaling, and monitoring.",
        "reports_to": "CEO",
        "manages": [],
    },
    "ai_research": {
        "title": "AI Research Department",
        "role": "LLM strategy, ML models, AI integration, and optimization.",
        "reports_to": "CEO",
        "manages": [],
    },
    "architecture": {
        "title": "System Architecture Department",
        "role": "System design, data flow, service boundaries, and resilience.",
        "reports_to": "CEO",
        "manages": [],
    },
    "hr": {
        "title": "Human Resources Department",
        "role": "Hiring plans, role definitions, team structure, and onboarding.",
        "reports_to": "CEO",
        "manages": [],
    },
    "finance": {
        "title": "Finance Department",
        "role": "Cost estimates, budgets, pricing, financial planning, and ROI.",
        "reports_to": "CEO",
        "manages": [],
    },
    "marketing": {
        "title": "Marketing Department",
        "role": "Positioning, branding, go-to-market strategy, and user acquisition.",
        "reports_to": "CEO",
        "manages": [],
    },
    "presentation": {
        "title": "Reporting & Presentation Department",
        "role": "Executive reports, summaries, presentations, and delivery documentation.",
        "reports_to": "CEO",
        "manages": [],
    },
}


def get_active_structure(selected):
    active = [
        department for department in selected
        if department in ORG_CHART and department != "CEO"
    ]
    return {
        "CEO": {
            "title": ORG_CHART["CEO"]["title"],
            "role": ORG_CHART["CEO"]["role"],
            "active_departments": active,
        },
        "departments": {
            department: {
                "title": ORG_CHART[department]["title"],
                "role": ORG_CHART[department]["role"],
                "reports_to": "CEO",
            }
            for department in active
        },
    }


def get_full_chart():
    return ORG_CHART
