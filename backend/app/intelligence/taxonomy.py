"""Multi-industry canonical skill taxonomy for SkillBridge Resume Intelligence."""

SKILL_TAXONOMY = [
    # Software & IT
    {"slug": "python", "label": "Python", "industry": "Software & IT", "category": "Programming", "aliases": ["python3", "py"]},
    {"slug": "javascript", "label": "JavaScript", "industry": "Software & IT", "category": "Programming", "aliases": ["js", "ecmascript"]},
    {"slug": "typescript", "label": "TypeScript", "industry": "Software & IT", "category": "Programming", "aliases": ["ts"]},
    {"slug": "java", "label": "Java", "industry": "Software & IT", "category": "Programming", "aliases": ["core java"]},
    {"slug": "react", "label": "React", "industry": "Software & IT", "category": "Frontend", "aliases": ["reactjs", "react.js"]},
    {"slug": "nodejs", "label": "Node.js", "industry": "Software & IT", "category": "Backend", "aliases": ["node.js", "node js"]},
    {"slug": "flask", "label": "Flask", "industry": "Software & IT", "category": "Backend", "aliases": []},
    {"slug": "django", "label": "Django", "industry": "Software & IT", "category": "Backend", "aliases": []},
    {"slug": "fastapi", "label": "FastAPI", "industry": "Software & IT", "category": "Backend", "aliases": []},
    {"slug": "sql", "label": "SQL", "industry": "Software & IT", "category": "Database", "aliases": ["mysql", "postgresql", "sqlite", "tsql"]},
    {"slug": "mongodb", "label": "MongoDB", "industry": "Software & IT", "category": "Database", "aliases": ["mongo", "pymongo"]},
    {"slug": "docker", "label": "Docker", "industry": "Software & IT", "category": "DevOps", "aliases": ["containerization"]},
    {"slug": "kubernetes", "label": "Kubernetes", "industry": "Software & IT", "category": "DevOps", "aliases": ["k8s"]},
    {"slug": "aws", "label": "AWS", "industry": "Software & IT", "category": "Cloud", "aliases": ["amazon web services"]},
    {"slug": "git", "label": "Git", "industry": "Software & IT", "category": "Tools", "aliases": ["github", "gitlab"]},
    {"slug": "rest-api", "label": "REST API", "industry": "Software & IT", "category": "Architecture", "aliases": ["restful api", "restful apis", "rest apis"]},
    {"slug": "machine-learning", "label": "Machine Learning", "industry": "Software & IT", "category": "AI/ML", "aliases": ["ml", "scikit-learn", "sklearn"]},
    {"slug": "data-analysis", "label": "Data Analysis", "industry": "Software & IT", "category": "Analytics", "aliases": ["pandas", "numpy", "data analytics"]},
    {"slug": "tailwind-css", "label": "Tailwind CSS", "industry": "Software & IT", "category": "Frontend", "aliases": ["tailwindcss"]},
    {"slug": "cicd", "label": "CI/CD", "industry": "Software & IT", "category": "DevOps", "aliases": ["github actions", "jenkins"]},

    # Finance & Accounting
    {"slug": "financial-modeling", "label": "Financial Modeling", "industry": "Finance & Accounting", "category": "Analysis", "aliases": ["dcf modeling", "valuation"]},
    {"slug": "excel", "label": "Microsoft Excel", "industry": "Finance & Accounting", "category": "Tools", "aliases": ["excel", "ms excel", "vlookup", "pivot tables"]},
    {"slug": "tally", "label": "Tally", "industry": "Finance & Accounting", "category": "Accounting", "aliases": ["tally prime", "tally erp"]},
    {"slug": "gst-taxation", "label": "GST & Taxation", "industry": "Finance & Accounting", "category": "Compliance", "aliases": ["gst", "taxation", "income tax"]},
    {"slug": "auditing", "label": "Auditing", "industry": "Finance & Accounting", "category": "Compliance", "aliases": ["internal audit", "statutory audit"]},
    {"slug": "ifrs", "label": "IFRS", "industry": "Finance & Accounting", "category": "Reporting", "aliases": ["financial reporting", "gaap"]},
    {"slug": "risk-management", "label": "Risk Management", "industry": "Finance & Accounting", "category": "Finance", "aliases": ["credit risk", "financial risk"]},

    # Healthcare & Life Sciences
    {"slug": "clinical-research", "label": "Clinical Research", "industry": "Healthcare & Life Sciences", "category": "Research", "aliases": ["clinical trials", "gcp", "good clinical practice"]},
    {"slug": "ehr", "label": "Electronic Health Records", "industry": "Healthcare & Life Sciences", "category": "Systems", "aliases": ["ehr", "emr"]},
    {"slug": "hipaa", "label": "HIPAA Compliance", "industry": "Healthcare & Life Sciences", "category": "Compliance", "aliases": ["hipaa"]},
    {"slug": "medical-coding", "label": "Medical Coding", "industry": "Healthcare & Life Sciences", "category": "Operations", "aliases": ["icd-10", "cpt coding"]},
    {"slug": "pharmacology", "label": "Pharmacology", "industry": "Healthcare & Life Sciences", "category": "Science", "aliases": ["pharmacovigilance"]},
    {"slug": "biostatistics", "label": "Biostatistics", "industry": "Healthcare & Life Sciences", "category": "Analytics", "aliases": ["epidemiology"]},

    # Marketing, Sales & Business
    {"slug": "digital-marketing", "label": "Digital Marketing", "industry": "Marketing & Business", "category": "Marketing", "aliases": ["performance marketing"]},
    {"slug": "seo", "label": "SEO", "industry": "Marketing & Business", "category": "Marketing", "aliases": ["search engine optimization", "sem"]},
    {"slug": "google-analytics", "label": "Google Analytics", "industry": "Marketing & Business", "category": "Analytics", "aliases": ["ga4"]},
    {"slug": "crm", "label": "CRM", "industry": "Marketing & Business", "category": "Sales", "aliases": ["salesforce", "hubspot"]},
    {"slug": "b2b-sales", "label": "B2B Sales", "industry": "Marketing & Business", "category": "Sales", "aliases": ["lead generation", "account management"]},
    {"slug": "project-management", "label": "Project Management", "industry": "Marketing & Business", "category": "Management", "aliases": ["agile", "scrum", "stakeholder management"]},
    {"slug": "market-research", "label": "Market Research", "industry": "Marketing & Business", "category": "Strategy", "aliases": ["brand management", "content strategy"]},

    # Core Engineering & Manufacturing
    {"slug": "autocad", "label": "AutoCAD", "industry": "Core Engineering", "category": "Design", "aliases": ["cad"]},
    {"slug": "solidworks", "label": "SolidWorks", "industry": "Core Engineering", "category": "Design", "aliases": ["3d modeling"]},
    {"slug": "matlab", "label": "MATLAB", "industry": "Core Engineering", "category": "Simulation", "aliases": ["simulink"]},
    {"slug": "plc-programming", "label": "PLC Programming", "industry": "Core Engineering", "category": "Automation", "aliases": ["scada", "industrial automation"]},
    {"slug": "six-sigma", "label": "Six Sigma", "industry": "Core Engineering", "category": "Quality", "aliases": ["lean manufacturing", "quality assurance"]},
    {"slug": "supply-chain", "label": "Supply Chain Management", "industry": "Core Engineering", "category": "Operations", "aliases": ["inventory control", "logistics"]},
    {"slug": "embedded-systems", "label": "Embedded Systems", "industry": "Core Engineering", "category": "Hardware", "aliases": ["iot", "microcontrollers"]},

    # Human Resources
    {"slug": "talent-acquisition", "label": "Talent Acquisition", "industry": "Human Resources", "category": "HR", "aliases": ["recruitment", "recruiting", "sourcing"]},
    {"slug": "hr-operations", "label": "HR Operations", "industry": "Human Resources", "category": "HR", "aliases": ["human resources", "hris", "employee relations"]},
    {"slug": "payroll", "label": "Payroll Management", "industry": "Human Resources", "category": "HR", "aliases": ["payroll", "compensation and benefits"]},
    {"slug": "performance-management", "label": "Performance Management", "industry": "Human Resources", "category": "HR", "aliases": ["talent management", "onboarding"]},
]

AMBIGUOUS_SHORT_ALIASES = {"py", "js", "ts", "ml"}


def get_skill_lookup():
    by_slug = {}
    term_to_skill = {}
    for item in SKILL_TAXONOMY:
        by_slug[item["slug"]] = item
        term_to_skill[item["label"].lower()] = item
        for alias in item["aliases"]:
            term_to_skill[alias.lower()] = item
    return by_slug, term_to_skill
