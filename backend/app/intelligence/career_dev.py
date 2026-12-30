"""Stage 4 Career Development Intelligence: Skill Gaps, Prerequisite Roadmaps, Learning Hub, Adaptive Assessments, and Job Insights."""
from collections import Counter, defaultdict, deque
from datetime import datetime, timezone
from app.intelligence.taxonomy import SKILL_TAXONOMY, get_skill_lookup

# Prerequisite graph: skill -> list of foundational skills recommended first
SKILL_PREREQUISITES = {
    "Flask": ["Python"],
    "Django": ["Python"],
    "FastAPI": ["Python"],
    "REST API": ["Python"],
    "Machine Learning": ["Python", "Data Analysis"],
    "Data Analysis": ["Python", "SQL"],
    "React": ["JavaScript"],
    "TypeScript": ["JavaScript"],
    "Node.js": ["JavaScript"],
    "Tailwind CSS": ["JavaScript"],
    "Docker": ["Git"],
    "Kubernetes": ["Docker"],
    "CI/CD": ["Git", "Docker"],
    "AWS": ["Docker", "REST API"],
    "Google Analytics": ["Digital Marketing"],
    "SEO": ["Digital Marketing"],
    "Financial Modeling": ["Microsoft Excel"],
    "IFRS": ["Auditing"],
    "Risk Management": ["Financial Modeling"],
    "Payroll Management": ["HR Operations"],
    "Performance Management": ["HR Operations"],
    "Biostatistics": ["Clinical Research"],
    "Six Sigma": ["Supply Chain Management"],
    "PLC Programming": ["Embedded Systems"],
}

ROLE_REQUIREMENTS = {
    "Backend Python Developer": {
        "industry": "Software & IT",
        "required_skills": ["Python", "SQL", "REST API", "Flask", "Git"],
        "preferred_skills": ["MongoDB", "Docker", "AWS", "CI/CD"],
    },
    "Java Backend Developer": {
        "industry": "Software & IT",
        "required_skills": ["Java", "SQL", "REST API", "Git"],
        "preferred_skills": ["Docker", "AWS", "CI/CD"],
    },
    "Full Stack Developer": {
        "industry": "Software & IT",
        "required_skills": ["JavaScript", "React", "Node.js", "SQL", "Git"],
        "preferred_skills": ["TypeScript", "MongoDB", "Docker", "Tailwind CSS"],
    },
    "Data & ML Analyst": {
        "industry": "Software & IT",
        "required_skills": ["Python", "SQL", "Data Analysis", "Machine Learning"],
        "preferred_skills": ["MongoDB", "AWS", "Git"],
    },
    "Digital Marketing Specialist": {
        "industry": "Marketing & Business",
        "required_skills": ["Digital Marketing", "SEO", "Google Analytics", "Market Research"],
        "preferred_skills": ["CRM", "Project Management"],
    },
    "Financial Analyst": {
        "industry": "Finance & Accounting",
        "required_skills": ["Microsoft Excel", "Financial Modeling", "IFRS", "Auditing"],
        "preferred_skills": ["GST & Taxation", "Risk Management", "Tally"],
    },
    "HR Generalist": {
        "industry": "Human Resources",
        "required_skills": ["Talent Acquisition", "HR Operations", "Payroll Management", "Performance Management"],
        "preferred_skills": ["Microsoft Excel", "Project Management"],
    },
    "Clinical Research Associate": {
        "industry": "Healthcare & Life Sciences",
        "required_skills": ["Clinical Research", "HIPAA Compliance", "Electronic Health Records"],
        "preferred_skills": ["Biostatistics", "Pharmacology", "Medical Coding"],
    },
    "Automation & Operations Engineer": {
        "industry": "Core Engineering",
        "required_skills": ["AutoCAD", "PLC Programming", "Six Sigma", "Supply Chain Management"],
        "preferred_skills": ["MATLAB", "SolidWorks", "Embedded Systems"],
    },
}

VERIFIED_AT = "2026-12-30"

LEARNING_CATALOG = [
    {"id": "res-python-docs", "skill": "Python", "industry": "Software & IT", "title": "The Official Python Tutorial", "provider": "Python Software Foundation", "url": "https://docs.python.org/3/tutorial/", "resource_type": "Official Docs", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-fcc-python", "skill": "Python", "industry": "Software & IT", "title": "Scientific Computing with Python", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/scientific-computing-with-python/", "resource_type": "Course", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-edx-cs50p", "skill": "Python", "industry": "Software & IT", "title": "CS50's Introduction to Programming with Python", "provider": "edX / Harvard", "url": "https://www.edx.org/learn/python/harvard-university-cs50-s-introduction-to-programming-with-python", "resource_type": "Course", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free_audit_paid_cert", "is_free": True, "paid_note": "Free to audit; verified certificate is paid", "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-yt-cwh-python-hi", "skill": "Python", "industry": "Software & IT", "title": "Python for Beginners (100 Days of Code Playlist)", "provider": "CodeWithHarry (YouTube)", "url": "https://www.youtube.com/playlist?list=PLu0W_9lII9agwh1XjRt242xIpHhPT2llg", "resource_type": "Playlist", "difficulty": "Beginner", "language": "Hindi", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-yt-eik-python-kn", "skill": "Python", "industry": "Software & IT", "title": "Python Programming in Kannada Playlist", "provider": "Engineering in Kannada (YouTube)", "url": "https://www.youtube.com/playlist?list=PLlGueSbLhZoBRnTsGiYN64ZOzQn14pQ1u", "resource_type": "Playlist", "difficulty": "Beginner", "language": "Kannada", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-flask-docs", "skill": "Flask", "industry": "Software & IT", "title": "Flask Official Quickstart & Tutorial", "provider": "Pallets Projects", "url": "https://flask.palletsprojects.com/en/stable/tutorial/", "resource_type": "Official Docs", "difficulty": "Intermediate", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-js-mdn", "skill": "JavaScript", "industry": "Software & IT", "title": "MDN JavaScript Guide", "provider": "Mozilla MDN", "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", "resource_type": "Official Docs", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-fcc-js", "skill": "JavaScript", "industry": "Software & IT", "title": "JavaScript Algorithms & Data Structures", "provider": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/javascript-algorithms-and-data-structures-v8/", "resource_type": "Practice Exercises", "difficulty": "Intermediate", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-yt-apna-js-hi", "skill": "JavaScript", "industry": "Software & IT", "title": "JavaScript Full Course Playlist", "provider": "Apna College (YouTube)", "url": "https://www.youtube.com/playlist?list=PLGjplNEQ1it_oTvuLRNqXfz_v_0pq6unW", "resource_type": "Playlist", "difficulty": "Beginner", "language": "Hindi", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-react-learn", "skill": "React", "industry": "Software & IT", "title": "React Official Learn Guide", "provider": "React Team", "url": "https://react.dev/learn", "resource_type": "Interactive Tutorial", "difficulty": "Intermediate", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-sql-pg", "skill": "SQL", "industry": "Software & IT", "title": "PostgreSQL Official SQL Tutorial", "provider": "PostgreSQL", "url": "https://www.postgresql.org/docs/current/tutorial.html", "resource_type": "Official Docs", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-ms-sql", "skill": "SQL", "industry": "Software & IT", "title": "Get Started Querying with Transact-SQL", "provider": "Microsoft Learn", "url": "https://learn.microsoft.com/en-us/training/paths/get-started-querying-with-transact-sql/", "resource_type": "Interactive Tutorial", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-yt-fcc-sql-en", "skill": "SQL", "industry": "Software & IT", "title": "SQL Tutorial - Full Database Course for Beginners", "provider": "freeCodeCamp (YouTube)", "url": "https://www.youtube.com/watch?v=HXV3zeQKqGY", "resource_type": "Video Tutorial", "difficulty": "Beginner", "language": "English", "duration_text": "4 hours 20 mins", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT, "thumbnail_url": "https://i.ytimg.com/vi/HXV3zeQKqGY/hqdefault.jpg"},
    {"id": "res-mongo-uni", "skill": "MongoDB", "industry": "Software & IT", "title": "MongoDB University Learning Paths", "provider": "MongoDB University", "url": "https://learn.mongodb.com/", "resource_type": "Course", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free_audit_paid_cert", "is_free": True, "paid_note": "Free learning; certification exam is paid", "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-docker-docs", "skill": "Docker", "industry": "Software & IT", "title": "Docker Get Started Workshop", "provider": "Docker Docs", "url": "https://docs.docker.com/get-started/", "resource_type": "Interactive Tutorial", "difficulty": "Intermediate", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-git-book", "skill": "Git", "industry": "Software & IT", "title": "Pro Git Book (Free Edition)", "provider": "Git SCM", "url": "https://git-scm.com/book/en/v2", "resource_type": "Reading Material", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-sklearn", "skill": "Machine Learning", "industry": "Software & IT", "title": "scikit-learn User Guide & Tutorials", "provider": "scikit-learn", "url": "https://scikit-learn.org/stable/user_guide.html", "resource_type": "Official Docs", "difficulty": "Intermediate", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-coursera-ml", "skill": "Machine Learning", "industry": "Software & IT", "title": "Machine Learning Specialization", "provider": "Coursera / DeepLearning.AI", "url": "https://www.coursera.org/specializations/machine-learning-introduction", "resource_type": "Course", "difficulty": "Intermediate", "language": "English", "duration_text": "Self-paced", "access_type": "free_audit_paid_cert", "is_free": True, "paid_note": "Free to audit course videos; graded assignments/certificate require payment or financial aid", "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-dm-google", "skill": "Digital Marketing", "industry": "Marketing & Business", "title": "Fundamentals of Digital Marketing", "provider": "Google Skillshop", "url": "https://skillshop.exceedlms.com/student/catalog/list?category_ids=7879-fundamentals-of-digital-marketing", "resource_type": "Course", "difficulty": "Beginner", "language": "English", "duration_text": "40 hours", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-hubspot-dm", "skill": "Digital Marketing", "industry": "Marketing & Business", "title": "Digital Marketing Certification Course", "provider": "HubSpot Academy", "url": "https://academy.hubspot.com/courses/digital-marketing", "resource_type": "Course", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-ga4-google", "skill": "Google Analytics", "industry": "Marketing & Business", "title": "Google Analytics 4 Training", "provider": "Google Skillshop", "url": "https://skillshop.exceedlms.com/student/catalog/list?category_ids=6431-google-analytics-4", "resource_type": "Course", "difficulty": "Intermediate", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-seo-google", "skill": "SEO", "industry": "Marketing & Business", "title": "SEO Starter Guide", "provider": "Google Search Central", "url": "https://developers.google.com/search/docs/fundamentals/seo-starter-guide", "resource_type": "Official Docs", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-hubspot-seo", "skill": "SEO", "industry": "Marketing & Business", "title": "SEO Training Course", "provider": "HubSpot Academy", "url": "https://academy.hubspot.com/courses/seo-training", "resource_type": "Course", "difficulty": "Intermediate", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-excel-ms", "skill": "Microsoft Excel", "industry": "Finance & Accounting", "title": "Excel Video Training", "provider": "Microsoft Support", "url": "https://support.microsoft.com/en-us/office/excel-video-training-9bc05390-e94c-46af-a5b3-d7c22f6990bb", "resource_type": "Video Tutorial", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-finmod-cfi", "skill": "Financial Modeling", "industry": "Finance & Accounting", "title": "Corporate Finance & Valuation Resources", "provider": "Corporate Finance Institute", "url": "https://corporatefinanceinstitute.com/resources/financial-modeling/", "resource_type": "Reading Material", "difficulty": "Intermediate", "language": "English", "duration_text": "Self-paced", "access_type": "free_preview", "is_free": True, "paid_note": "Free articles and templates; full FMVA program is paid", "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-hr-open", "skill": "HR Operations", "industry": "Human Resources", "title": "Human Resource Management Open Course", "provider": "Saylor Academy", "url": "https://learn.saylor.org/course/view.php?id=57", "resource_type": "Course", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-clinical-nih", "skill": "Clinical Research", "industry": "Healthcare & Life Sciences", "title": "Good Clinical Practice (GCP) Training", "provider": "NIH / NIDA", "url": "https://gcp.nidatraining.org/", "resource_type": "Course", "difficulty": "Intermediate", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-matlab-onramp", "skill": "MATLAB", "industry": "Core Engineering", "title": "MATLAB Onramp", "provider": "MathWorks", "url": "https://matlabacademy.mathworks.com/details/matlab-onramp/gettingstarted", "resource_type": "Interactive Tutorial", "difficulty": "Beginner", "language": "English", "duration_text": "2 hours", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-java-oracle", "skill": "Java", "industry": "Software & IT", "title": "The Java Tutorials", "provider": "Oracle", "url": "https://docs.oracle.com/javase/tutorial/", "resource_type": "Official Docs", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-java-dev", "skill": "Java", "industry": "Software & IT", "title": "Dev.java: Learn Java", "provider": "Oracle / OpenJDK", "url": "https://dev.java/learn/", "resource_type": "Interactive Tutorial", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-yt-cwh-java-hi", "skill": "Java", "industry": "Software & IT", "title": "Java Tutorials for Beginners Playlist", "provider": "CodeWithHarry (YouTube)", "url": "https://www.youtube.com/playlist?list=PLu0W_9lII9agS67Uits0UnJyrYiXhDS6q", "resource_type": "Playlist", "difficulty": "Beginner", "language": "Hindi", "duration_text": "Self-paced", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-coursera-java", "skill": "Java", "industry": "Software & IT", "title": "Java Programming and Software Engineering Fundamentals", "provider": "Coursera / Duke University", "url": "https://www.coursera.org/specializations/java-programming", "resource_type": "Course", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free_audit_paid_cert", "is_free": True, "paid_note": "Free to audit course videos; graded assignments/certificate require payment or financial aid", "link_verified": True, "verified_at": VERIFIED_AT},
    {"id": "res-yt-fcc-java-en", "skill": "Java", "industry": "Software & IT", "title": "Learn Java 8 - Full Tutorial for Beginners", "provider": "freeCodeCamp (YouTube)", "url": "https://www.youtube.com/watch?v=grEKMHGYyns", "resource_type": "Video Tutorial", "difficulty": "Beginner", "language": "English", "duration_text": "9 hours 30 mins", "access_type": "free", "is_free": True, "paid_note": None, "link_verified": True, "verified_at": VERIFIED_AT, "thumbnail_url": "https://i.ytimg.com/vi/grEKMHGYyns/hqdefault.jpg"},
    {"id": "res-coursera-data", "skill": "Data Analysis", "industry": "Software & IT", "title": "Google Data Analytics Professional Certificate", "provider": "Coursera / Google", "url": "https://www.coursera.org/professional-certificates/google-data-analytics", "resource_type": "Course", "difficulty": "Beginner", "language": "English", "duration_text": "Self-paced", "access_type": "free_audit_paid_cert", "is_free": True, "paid_note": "Free to audit individual courses; certificate requires Coursera subscription or financial aid", "link_verified": True, "verified_at": VERIFIED_AT},
]

# Validated multi-difficulty question bank (12 per skill = 72 total; correct_index stays strictly server-side until answered)
QUESTION_BANK = [
    # Python (12: 4 easy, 4 medium, 4 hard)
    {"id": "q-py-e1", "skill": "Python", "difficulty": "easy", "question": "Which data structure in Python stores unique unordered elements?", "options": ["list", "tuple", "set", "dict"], "correct_index": 2, "explanation": "A Python set stores unique, unordered hashable elements."},
    {"id": "q-py-e2", "skill": "Python", "difficulty": "easy", "question": "What keyword defines a function in Python?", "options": ["func", "def", "function", "lambda_def"], "correct_index": 1, "explanation": "Standard named functions in Python are defined with `def`."},
    {"id": "q-py-e3", "skill": "Python", "difficulty": "easy", "question": "Which built-in function returns the number of items in a list?", "options": ["count()", "size()", "len()", "length()"], "correct_index": 2, "explanation": "`len()` returns the length of sequences and collections in Python."},
    {"id": "q-py-e4", "skill": "Python", "difficulty": "easy", "question": "Which collection type is immutable after creation?", "options": ["list", "dict", "set", "tuple"], "correct_index": 3, "explanation": "Tuples cannot be modified in place after creation."},
    {"id": "q-py-m1", "skill": "Python", "difficulty": "medium", "question": "What does `enumerate(items, start=1)` yield on each iteration?", "options": ["Only the index", "A (index, value) tuple starting at 1", "A dictionary", "Only non-null values"], "correct_index": 1, "explanation": "`enumerate` yields `(index, value)` pairs starting from `start`."},
    {"id": "q-py-m2", "skill": "Python", "difficulty": "medium", "question": "Why are mutable default arguments like `def f(x=[]):` discouraged?", "options": ["SyntaxError in Python 3", "The default list is shared across calls", "Lists cannot be inside functions", "It slows down imports"], "correct_index": 1, "explanation": "Default arguments are evaluated once at function definition time, so mutating them persists across calls."},
    {"id": "q-py-m3", "skill": "Python", "difficulty": "medium", "question": "What does `dict.get('k', 0)` return when `'k'` is absent?", "options": ["Raises KeyError", "Returns None", "Returns 0", "Inserts 'k': 0 into dict"], "correct_index": 2, "explanation": "`dict.get(key, default)` safely returns `default` without modifying the dictionary."},
    {"id": "q-py-m4", "skill": "Python", "difficulty": "medium", "question": "Which statement creates a virtual environment using Python's standard library?", "options": ["python -m venv .venv", "pip install venv", "python --env create", "virtualenv --init"], "correct_index": 0, "explanation": "Python's built-in `venv` module is invoked via `python -m venv <dir>`."},
    {"id": "q-py-h1", "skill": "Python", "difficulty": "hard", "question": "Which protocol allows an object to be used in a `with` statement?", "options": ["__iter__ and __next__", "__enter__ and __exit__", "__call__ and __del__", "__getattr__ and __setattr__"], "correct_index": 1, "explanation": "Context managers implement `__enter__` and `__exit__`."},
    {"id": "q-py-h2", "skill": "Python", "difficulty": "hard", "question": "What is the main advantage of a generator expression `(x*x for x in range(n))` over a list comprehension?", "options": ["Faster random indexing", "Lazy evaluation with O(1) memory", "Automatic multiprocessing", "Immutable elements"], "correct_index": 1, "explanation": "Generators yield items lazily one at a time instead of materializing the entire list in memory."},
    {"id": "q-py-h3", "skill": "Python", "difficulty": "hard", "question": "In CPython, what does the Global Interpreter Lock (GIL) primarily synchronize?", "options": ["Database connections", "Execution of Python bytecode across threads in one process", "Disk I/O buffers", "HTTP socket timeouts"], "correct_index": 1, "explanation": "The GIL ensures only one thread executes Python bytecode at a time per process."},
    {"id": "q-py-h4", "skill": "Python", "difficulty": "hard", "question": "What does `@functools.wraps(fn)` preserve when writing a decorator?", "options": ["Only return values", "The wrapped function's name, docstring, and metadata", "Thread safety", "Type checking at runtime"], "correct_index": 1, "explanation": "`@wraps` copies `__name__`, `__doc__`, and other attributes from the wrapped function."},

    # SQL (12: 4 easy, 4 medium, 4 hard)
    {"id": "q-sql-e1", "skill": "SQL", "difficulty": "easy", "question": "Which SQL clause filters rows before grouping?", "options": ["HAVING", "WHERE", "ORDER BY", "GROUP BY"], "correct_index": 1, "explanation": "`WHERE` filters individual rows before `GROUP BY` aggregation."},
    {"id": "q-sql-e2", "skill": "SQL", "difficulty": "easy", "question": "Which keyword removes duplicate rows from a SELECT result?", "options": ["UNIQUE", "DISTINCT", "SINGLE", "FILTER"], "correct_index": 1, "explanation": "`SELECT DISTINCT` eliminates duplicate result rows."},
    {"id": "q-sql-e3", "skill": "SQL", "difficulty": "easy", "question": "Which SQL command adds new rows to a table?", "options": ["ADD INTO", "INSERT INTO", "UPDATE ROW", "APPEND"], "correct_index": 1, "explanation": "`INSERT INTO` inserts new records into a table."},
    {"id": "q-sql-e4", "skill": "SQL", "difficulty": "easy", "question": "Which aggregate function counts non-NULL values in a column?", "options": ["SUM()", "TOTAL()", "COUNT()", "LEN()"], "correct_index": 2, "explanation": "`COUNT(col)` counts rows where `col` is not NULL."},
    {"id": "q-sql-m1", "skill": "SQL", "difficulty": "medium", "question": "What does a LEFT JOIN return when there is no match in the right table?", "options": ["Drops the left row", "Raises an error", "Keeps the left row with NULLs for right columns", "Duplicates the left row"], "correct_index": 2, "explanation": "LEFT JOIN preserves every row from the left table and fills unmatched right columns with NULL."},
    {"id": "q-sql-m2", "skill": "SQL", "difficulty": "medium", "question": "Which clause filters aggregated groups?", "options": ["WHERE", "HAVING", "DISTINCT", "LIMIT"], "correct_index": 1, "explanation": "`HAVING` filters groups created by `GROUP BY`."},
    {"id": "q-sql-m3", "skill": "SQL", "difficulty": "medium", "question": "What is the difference between `UNION` and `UNION ALL`?", "options": ["UNION ALL removes duplicates", "UNION removes duplicates while UNION ALL keeps all rows", "UNION sorts descending", "They are identical"], "correct_index": 1, "explanation": "`UNION` deduplicates combined rows; `UNION ALL` appends all rows without deduplication overhead."},
    {"id": "q-sql-m4", "skill": "SQL", "difficulty": "medium", "question": "Which constraint enforces that a column value matches a primary key in another table?", "options": ["CHECK", "UNIQUE", "FOREIGN KEY", "DEFAULT"], "correct_index": 2, "explanation": "A `FOREIGN KEY` enforces referential integrity between tables."},
    {"id": "q-sql-h1", "skill": "SQL", "difficulty": "hard", "question": "Why does a composite index `(a, b)` speed up `WHERE a = 1` more than `WHERE b = 2`?", "options": ["Leftmost prefix rule", "B-trees hash column `a` only", "`b` cannot be indexed", "SQL ignores second columns"], "correct_index": 0, "explanation": "B-tree composite indexes are ordered by the leftmost column first."},
    {"id": "q-sql-h2", "skill": "SQL", "difficulty": "hard", "question": "Which window function assigns consecutive ranks without gaps when ties occur?", "options": ["ROW_NUMBER()", "RANK()", "DENSE_RANK()", "NTILE()"], "correct_index": 2, "explanation": "`DENSE_RANK()` assigns the same rank to ties without skipping the next rank number."},
    {"id": "q-sql-h3", "skill": "SQL", "difficulty": "hard", "question": "In ACID transactions, what does Isolation guarantee?", "options": ["Data survives power loss", "Concurrent transactions do not corrupt each other's intermediate state", "Foreign keys never fail", "Queries always use indexes"], "correct_index": 1, "explanation": "Isolation controls how concurrent transactions see uncommitted or simultaneous changes."},
    {"id": "q-sql-h4", "skill": "SQL", "difficulty": "hard", "question": "Why can wrapping an indexed column in `WHERE YEAR(created_at) = 2026` prevent index usage?", "options": ["YEAR() returns a string", "Applying a function to the column makes the predicate non-sargable", "Dates cannot be indexed", "SQL forbids YEAR() in WHERE"], "correct_index": 1, "explanation": "Functions on indexed columns usually prevent B-tree range scans; range bounds (`>=` and `<`) keep it sargable."},

    # JavaScript (12: 4 easy, 4 medium, 4 hard)
    {"id": "q-js-e1", "skill": "JavaScript", "difficulty": "easy", "question": "Which keyword declares a block-scoped variable that cannot be reassigned?", "options": ["var", "let", "const", "static"], "correct_index": 2, "explanation": "`const` creates a block-scoped binding that cannot be reassigned."},
    {"id": "q-js-e2", "skill": "JavaScript", "difficulty": "easy", "question": "Which operator checks both value and type equality without coercion?", "options": ["==", "=", "===", "!="], "correct_index": 2, "explanation": "Strict equality (`===`) checks both type and value."},
    {"id": "q-js-e3", "skill": "JavaScript", "difficulty": "easy", "question": "Which method converts a JSON string into a JavaScript object?", "options": ["JSON.stringify()", "JSON.parse()", "JSON.decode()", "Object.fromJSON()"], "correct_index": 1, "explanation": "`JSON.parse()` parses a JSON string into a JavaScript value/object."},
    {"id": "q-js-e4", "skill": "JavaScript", "difficulty": "easy", "question": "Which array method adds one or more elements to the end of an array?", "options": ["shift()", "unshift()", "push()", "pop()"], "correct_index": 2, "explanation": "`push()` appends elements to the end of an array."},
    {"id": "q-js-m1", "skill": "JavaScript", "difficulty": "medium", "question": "What does `Array.prototype.map()` return?", "options": ["The original array mutated", "A new array of transformed elements", "A single accumulated value", "A boolean"], "correct_index": 1, "explanation": "`map()` returns a new array of the same length without mutating the source array."},
    {"id": "q-js-m2", "skill": "JavaScript", "difficulty": "medium", "question": "What is a closure in JavaScript?", "options": ["A syntax error in strict mode", "A function retaining access to its lexical outer scope after the outer function returns", "A way to freeze objects", "An async loop"], "correct_index": 1, "explanation": "Closures capture references to variables from their enclosing lexical scope."},
    {"id": "q-js-m3", "skill": "JavaScript", "difficulty": "medium", "question": "What does `Promise.all([p1, p2])` do if `p1` rejects?", "options": ["Waits and ignores p1", "Immediately rejects with p1's reason", "Returns null for p1", "Retries p1 automatically"], "correct_index": 1, "explanation": "`Promise.all` fails fast and rejects as soon as any input promise rejects."},
    {"id": "q-js-m4", "skill": "JavaScript", "difficulty": "medium", "question": "What does optional chaining `user?.profile?.city` return if `profile` is null?", "options": ["Throws TypeError", "null", "undefined", "false"], "correct_index": 2, "explanation": "Optional chaining short-circuits and evaluates to `undefined` when a base reference is nullish."},
    {"id": "q-js-h1", "skill": "JavaScript", "difficulty": "hard", "question": "In the JavaScript event loop, which queue runs first after the current call stack clears?", "options": ["Macrotask queue (setTimeout)", "Microtask queue (Promise.then)", "Animation frame queue", "I/O polling queue"], "correct_index": 1, "explanation": "Microtasks (such as resolved Promise callbacks) drain before the next macrotask."},
    {"id": "q-js-h2", "skill": "JavaScript", "difficulty": "hard", "question": "Why does `AbortController` help prevent race conditions in React `useEffect` fetches?", "options": ["It caches responses in localStorage", "It cancels in-flight fetch requests when dependencies change or the component unmounts", "It increases browser thread count", "It bypasses CORS"], "correct_index": 1, "explanation": "Passing `controller.signal` to `fetch` lets cleanup abort stale requests cleanly."},
    {"id": "q-js-h3", "skill": "JavaScript", "difficulty": "hard", "question": "What is the key difference between `WeakMap` and `Map`?", "options": ["WeakMap keys must be strings", "WeakMap holds weak references to object keys, allowing garbage collection", "WeakMap is sorted alphabetically", "WeakMap supports JSON.stringify"], "correct_index": 1, "explanation": "Object keys in `WeakMap` do not prevent garbage collection when no other references exist."},
    {"id": "q-js-h4", "skill": "JavaScript", "difficulty": "hard", "question": "In ES modules, how are imported bindings treated?", "options": ["Shallow copies at import time", "Read-only live bindings to the exporting module", "Mutable global variables", "Evaluated lazily on every property access"], "correct_index": 1, "explanation": "ESM imports are live, read-only views of the exported bindings."},

    # Digital Marketing (12: 4 easy, 4 medium, 4 hard)
    {"id": "q-dm-e1", "skill": "Digital Marketing", "difficulty": "easy", "question": "What does CTR stand for in digital campaigns?", "options": ["Cost To Reach", "Click-Through Rate", "Conversion Tracking Ratio", "Customer Target Return"], "correct_index": 1, "explanation": "CTR is Click-Through Rate: clicks divided by impressions."},
    {"id": "q-dm-e2", "skill": "Digital Marketing", "difficulty": "easy", "question": "Which channel focuses on ranking pages in unpaid search results?", "options": ["PPC", "SEO", "Display Ads", "Affiliate"], "correct_index": 1, "explanation": "Search Engine Optimization (SEO) improves visibility in organic search results."},
    {"id": "q-dm-e3", "skill": "Digital Marketing", "difficulty": "easy", "question": "What does CPC mean in paid advertising?", "options": ["Cost Per Click", "Conversion Per Campaign", "Clicks Per Customer", "Cost Per Channel"], "correct_index": 0, "explanation": "CPC (Cost Per Click) is the amount paid each time a user clicks an ad."},
    {"id": "q-dm-e4", "skill": "Digital Marketing", "difficulty": "easy", "question": "What is a landing page primarily designed to do?", "options": ["Store server logs", "Guide visitors toward a specific conversion goal", "Host robots.txt", "Replace the homepage navigation"], "correct_index": 1, "explanation": "A landing page focuses visitor attention on a clear call-to-action."},
    {"id": "q-dm-m1", "skill": "Digital Marketing", "difficulty": "medium", "question": "Which metric measures revenue generated divided by ad spend?", "options": ["CPM", "ROAS", "Bounce Rate", "Impressions"], "correct_index": 1, "explanation": "ROAS (Return on Ad Spend) evaluates revenue generated per unit of ad spend."},
    {"id": "q-dm-m2", "skill": "Digital Marketing", "difficulty": "medium", "question": "What is A/B testing in campaign optimization?", "options": ["Running ads only on Mondays", "Comparing two variants with split traffic to measure which performs better", "Deleting low-traffic pages", "Buying backlinks"], "correct_index": 1, "explanation": "A/B testing isolates a single variable across randomized audience splits."},
    {"id": "q-dm-m3", "skill": "Digital Marketing", "difficulty": "medium", "question": "Which HTML tag most directly influences the clickable headline in search results?", "options": ["<footer>", "<title>", "<script>", "<canvas>"], "correct_index": 1, "explanation": "Search engines primarily use the `<title>` tag for result headlines."},
    {"id": "q-dm-m4", "skill": "Digital Marketing", "difficulty": "medium", "question": "What is remarketing (retargeting)?", "options": ["Sending cold emails to purchased lists", "Showing ads to users who previously visited your site or app", "Renaming a brand", "Blocking search crawlers"], "correct_index": 1, "explanation": "Remarketing re-engages past visitors based on prior site/app interactions."},
    {"id": "q-dm-h1", "skill": "Digital Marketing", "difficulty": "hard", "question": "Why are UTM parameters added to campaign destination URLs?", "options": ["To improve page load speed", "To attribute traffic source, medium, and campaign accurately in analytics", "To boost organic Domain Authority directly", "To encrypt landing pages"], "correct_index": 1, "explanation": "UTM tags pass structured attribution metadata to analytics tools like GA4."},
    {"id": "q-dm-h2", "skill": "Digital Marketing", "difficulty": "hard", "question": "What problem does a `rel='canonical'` link tag solve for SEO?", "options": ["Fixes broken 404 images", "Tells search engines which URL is the authoritative version among duplicate pages", "Forces instant indexing", "Blocks mobile crawlers"], "correct_index": 1, "explanation": "Canonical tags consolidate ranking signals when similar content exists at multiple URLs."},
    {"id": "q-dm-h3", "skill": "Digital Marketing", "difficulty": "hard", "question": "Why might Last-Click attribution undervalue top-of-funnel campaigns?", "options": ["It counts only mobile users", "It gives 100% credit to the final touchpoint and ignores earlier discovery touches", "It double-counts impressions", "It excludes organic search"], "correct_index": 1, "explanation": "Last-Click ignores awareness and consideration interactions that preceded the final click."},
    {"id": "q-dm-h4", "skill": "Digital Marketing", "difficulty": "hard", "question": "If CAC is Rs. 1,200 and customer LTV is Rs. 1,000, what does that indicate?", "options": ["Strong unit economics", "Unsustainable acquisition cost exceeding lifetime value", "High organic CTR", "Low bounce rate"], "correct_index": 1, "explanation": "Healthy unit economics require LTV to exceed Customer Acquisition Cost (CAC)."},

    # Financial Modeling (12: 4 easy, 4 medium, 4 hard)
    {"id": "q-fm-e1", "skill": "Financial Modeling", "difficulty": "easy", "question": "Which three statements are linked in a standard 3-statement financial model?", "options": ["Sales, HR, Inventory", "Income Statement, Balance Sheet, Cash Flow Statement", "Tax Return, Audit Report, Ledger", "Budget, Invoice, Receipt"], "correct_index": 1, "explanation": "A 3-statement model links the Income Statement, Balance Sheet, and Cash Flow Statement."},
    {"id": "q-fm-e2", "skill": "Financial Modeling", "difficulty": "easy", "question": "What is Gross Profit equal to?", "options": ["Revenue minus Operating Expenses", "Revenue minus Cost of Goods Sold (COGS)", "Net Income plus Taxes", "Assets minus Liabilities"], "correct_index": 1, "explanation": "Gross Profit = Revenue - COGS."},
    {"id": "q-fm-e3", "skill": "Financial Modeling", "difficulty": "easy", "question": "On the Balance Sheet, what must Total Assets equal?", "options": ["Total Revenue", "Net Income", "Total Liabilities + Shareholders' Equity", "Operating Cash Flow"], "correct_index": 2, "explanation": "The fundamental accounting equation is Assets = Liabilities + Equity."},
    {"id": "q-fm-e4", "skill": "Financial Modeling", "difficulty": "easy", "question": "Why is Depreciation added back in Cash Flow from Operations?", "options": ["It is a cash inflow", "It is a non-cash expense that reduced Net Income", "It increases taxes paid", "It reduces inventory"], "correct_index": 1, "explanation": "Depreciation lowers accounting Net Income without an actual cash outflow in that period."},
    {"id": "q-fm-m1", "skill": "Financial Modeling", "difficulty": "medium", "question": "In a Discounted Cash Flow (DCF) model, what rate discounts Free Cash Flow to Firm (FCFF)?", "options": ["Cost of Equity only", "WACC (Weighted Average Cost of Capital)", "Risk-free rate only", "Inflation rate"], "correct_index": 1, "explanation": "FCFF belongs to all capital providers, so it is discounted at WACC."},
    {"id": "q-fm-m2", "skill": "Financial Modeling", "difficulty": "medium", "question": "How does an increase in Accounts Receivable affect Operating Cash Flow?", "options": ["Increases cash flow", "Reduces cash flow (cash not yet collected)", "No effect on cash flow", "Increases CapEx"], "correct_index": 1, "explanation": "Rising Accounts Receivable means revenue was booked on credit and cash has not yet arrived."},
    {"id": "q-fm-m3", "skill": "Financial Modeling", "difficulty": "medium", "question": "What does Enterprise Value (EV) add to Market Capitalization?", "options": ["Cash", "Total Debt (and subtracts Cash)", "Depreciation", "Dividends"], "correct_index": 1, "explanation": "EV = Market Cap + Total Debt - Cash (plus minority interest/preferred stock if applicable)."},
    {"id": "q-fm-m4", "skill": "Financial Modeling", "difficulty": "medium", "question": "What is the purpose of a sensitivity table in Excel modeling?", "options": ["Format fonts automatically", "Show how valuation changes across ranges of two key assumptions (e.g., WACC and terminal growth)", "Delete circular references", "Import live stock prices"], "correct_index": 1, "explanation": "Sensitivity analysis tests how outputs respond to changes in key driver assumptions."},
    {"id": "q-fm-h1", "skill": "Financial Modeling", "difficulty": "hard", "question": "What causes the Balance Sheet to fail to balance if Depreciation increases by 10 (tax rate 25%) and Cash Flow is not updated?", "options": ["Assets fall by 10 while Equity falls by 7.5", "Liabilities double", "Revenue increases by 10", "Nothing changes"], "correct_index": 0, "explanation": "Net Income falls by 7.5 (Equity), while PP&E falls by 10 before adding back the 10 non-cash Depreciation + 2.5 tax shield in Cash."},
    {"id": "q-fm-h2", "skill": "Financial Modeling", "difficulty": "hard", "question": "Why does linking Interest Expense to average Debt create a circular reference in a 3-statement model?", "options": ["Interest affects Net Income -> Cash -> Debt needed -> Interest", "Debt equals Equity", "Taxes are zero", "EBITDA excludes interest"], "correct_index": 0, "explanation": "Interest impacts Net Income and Cash Flow, which alters Debt balance, creating a circular loop."},
    {"id": "q-fm-h3", "skill": "Financial Modeling", "difficulty": "hard", "question": "In the Gordon Growth Terminal Value formula `FCFF*(1+g)/(WACC-g)`, what happens if `g >= WACC`?", "options": ["Value becomes zero", "The formula breaks down (infinite or negative nonsensical value)", "Tax shield doubles", "CapEx becomes negative"], "correct_index": 1, "explanation": "Perpetual growth `g` cannot exceed the discount rate `WACC` in a valid perpetuity model."},
    {"id": "q-fm-h4", "skill": "Financial Modeling", "difficulty": "hard", "question": "Which valuation multiple is best matched to Enterprise Value rather than Equity Value?", "options": ["P/E (Price / Earnings)", "EV / EBITDA", "Price / Book", "Dividend Yield"], "correct_index": 1, "explanation": "EBITDA is pre-debt/pre-interest, so it pairs consistently with Enterprise Value."},

    # Talent Acquisition (12: 4 easy, 4 medium, 4 hard)
    {"id": "q-hr-e1", "skill": "Talent Acquisition", "difficulty": "easy", "question": "What is the primary purpose of structured interviews?", "options": ["Ask random questions per candidate", "Evaluate all candidates consistently against job-related criteria", "Skip resume screening", "Automate payroll"], "correct_index": 1, "explanation": "Structured interviews reduce bias and improve comparability across candidates."},
    {"id": "q-hr-e2", "skill": "Talent Acquisition", "difficulty": "easy", "question": "What does ATS stand for in recruiting?", "options": ["Annual Tax System", "Applicant Tracking System", "Automated Training Schedule", "Candidate Salary Scale"], "correct_index": 1, "explanation": "An Applicant Tracking System manages job postings, candidates, and hiring stages."},
    {"id": "q-hr-e3", "skill": "Talent Acquisition", "difficulty": "easy", "question": "What is an Offer Acceptance Rate?", "options": ["Offers accepted divided by total offers extended", "Applicants interviewed divided by views", "Employees promoted per year", "Resumes parsed per hour"], "correct_index": 0, "explanation": "Offer Acceptance Rate measures the share of extended job offers accepted by candidates."},
    {"id": "q-hr-e4", "skill": "Talent Acquisition", "difficulty": "easy", "question": "What should a clear job description distinguish?", "options": ["Candidate home address", "Required vs. preferred qualifications", "Interviewer personal hobbies", "Unapproved salary rumors"], "correct_index": 1, "explanation": "Separating must-have requirements from nice-to-have skills improves candidate quality and clarity."},
    {"id": "q-hr-m1", "skill": "Talent Acquisition", "difficulty": "medium", "question": "Which metric measures the days from job requisition approval to candidate offer acceptance?", "options": ["Cost per Hire", "Time to Fill", "Attrition Rate", "eNPS"], "correct_index": 1, "explanation": "Time to Fill tracks the duration from requisition opening to accepted offer."},
    {"id": "q-hr-m2", "skill": "Talent Acquisition", "difficulty": "medium", "question": "What is Boolean sourcing?", "options": ["Paying bonuses in cash", "Using AND, OR, NOT operators to refine candidate searches", "Conducting group interviews", "Calculating payroll tax"], "correct_index": 1, "explanation": "Boolean operators combine or exclude keywords precisely when sourcing profiles."},
    {"id": "q-hr-m3", "skill": "Talent Acquisition", "difficulty": "medium", "question": "Why are behavioral interview questions ('Tell me about a time...') effective?", "options": ["They test trivia memory", "Past structured behavior predicts how candidates handle real work situations", "They shorten interviews to 2 minutes", "They replace work samples"], "correct_index": 1, "explanation": "Behavioral questions elicit concrete evidence of past actions and outcomes."},
    {"id": "q-hr-m4", "skill": "Talent Acquisition", "difficulty": "medium", "question": "What does Quality of Hire typically combine?", "options": ["Only resume page count", "Post-hire performance, retention, and hiring manager satisfaction", "Only interview length", "Number of job boards used"], "correct_index": 1, "explanation": "Quality of Hire evaluates how well new hires perform and stay over time."},
    {"id": "q-hr-h1", "skill": "Talent Acquisition", "difficulty": "hard", "question": "Why should candidate ranking models exclude demographic attributes such as age or gender?", "options": ["Database size limits", "Fairness, legal compliance, and job-relevance", "Faster SQL queries", "Shorter job descriptions"], "correct_index": 1, "explanation": "Hiring decisions and ranking must rely strictly on job-relevant qualifications."},
    {"id": "q-hr-h2", "skill": "Talent Acquisition", "difficulty": "hard", "question": "If 80% of candidates drop out during a 45-minute application form, what is the most likely bottleneck?", "options": ["Too few interviewers", "Excessive application friction hurting candidate experience", "High offer acceptance", "Strong employer brand"], "correct_index": 1, "explanation": "Long, repetitive forms cause severe top-of-funnel candidate drop-off."},
    {"id": "q-hr-h3", "skill": "Talent Acquisition", "difficulty": "hard", "question": "What is calibration between a recruiter and hiring manager before sourcing begins?", "options": ["Negotiating agency fees only", "Aligning on must-have competencies, bar, and interview scorecard upfront", "Sending rejection emails", "Setting office seating"], "correct_index": 1, "explanation": "Intake calibration prevents mismatched shortlists and wasted interview cycles."},
    {"id": "q-hr-h4", "skill": "Talent Acquisition", "difficulty": "hard", "question": "Why should structured interview scorecards be completed independently before panel debriefs?", "options": ["To save paper", "To prevent anchoring and groupthink bias among interviewers", "To hide feedback from HR", "To speed up payroll"], "correct_index": 1, "explanation": "Independent scoring prevents senior voices from swaying other interviewers' assessments."},

    # Expanded variations (6 more per skill = 18 per skill = 108 total; includes scenario & code-understanding)
    {"id": "q-py-e5", "skill": "Python", "difficulty": "easy", "format": "code_understanding", "question": "What is the output of `len({'a': 1, 'b': 2})`?", "options": ["1", "2", "4", "Error"], "correct_index": 1, "explanation": "`len()` on a dictionary returns the number of key-value pairs."},
    {"id": "q-py-e6", "skill": "Python", "difficulty": "easy", "format": "code_understanding", "question": "What does `'skillbridge'.upper()` evaluate to?", "options": ["'Skillbridge'", "'SKILLBRIDGE'", "'skillbridge'", "Error"], "correct_index": 1, "explanation": "`.upper()` returns a new uppercase string."},
    {"id": "q-py-m5", "skill": "Python", "difficulty": "medium", "format": "scenario", "question": "A script reads a 2 GB log file line by line. Which approach avoids loading the entire file into RAM?", "options": ["f.read().splitlines()", "for line in f:", "f.readlines()", "list(f.read())"], "correct_index": 1, "explanation": "Iterating directly over the file object streams one line at a time in O(1) memory."},
    {"id": "q-py-m6", "skill": "Python", "difficulty": "medium", "format": "code_understanding", "question": "What does `[x for x in [1, 2, 3, 4] if x % 2 == 0]` produce?", "options": ["[1, 3]", "[2, 4]", "[0, 2, 4]", "[4]"], "correct_index": 1, "explanation": "The list comprehension keeps even integers where `x % 2 == 0`."},
    {"id": "q-py-h5", "skill": "Python", "difficulty": "hard", "format": "scenario", "question": "You need a thread-safe atomic counter or shared cache in a Flask app running multiple workers. Where should state live?", "options": ["A module-level Python list", "An external store like MongoDB/Redis", "A local variable inside the route", "Global dict without locks"], "correct_index": 1, "explanation": "Separate worker processes do not share Python memory; external stores provide shared atomic state."},
    {"id": "q-py-h6", "skill": "Python", "difficulty": "hard", "format": "code_understanding", "question": "Why does `a = [[0]*3]*3; a[0][0] = 1` modify all three rows?", "options": ["Lists are immutable", "The outer list holds 3 references to the same inner list", "Python copies ints lazily", "Index 0 is special"], "correct_index": 1, "explanation": "Multiplying a list of mutable objects repeats references to the same inner list."},

    {"id": "q-sql-e5", "skill": "SQL", "difficulty": "easy", "format": "code_understanding", "question": "Which query returns top 5 highest salaries?", "options": ["SELECT * FROM emp ORDER BY salary DESC LIMIT 5;", "SELECT * FROM emp TOP 5;", "SELECT * FROM emp GROUP BY salary LIMIT 5;", "SELECT * FROM emp WHERE LIMIT = 5;"], "correct_index": 0, "explanation": "`ORDER BY salary DESC LIMIT 5` sorts descending and returns the first 5 rows."},
    {"id": "q-sql-e6", "skill": "SQL", "difficulty": "easy", "format": "conceptual", "question": "What does `NULL` represent in SQL?", "options": ["Zero", "Empty string", "Missing or unknown value", "False"], "correct_index": 2, "explanation": "In SQL, `NULL` denotes an unknown or missing value, distinct from 0 or ''."},
    {"id": "q-sql-m5", "skill": "SQL", "difficulty": "medium", "format": "scenario", "question": "You want every department listed even if it has 0 employees. Which join starts from `departments`?", "options": ["INNER JOIN employees", "LEFT JOIN employees", "CROSS JOIN employees", "SELF JOIN"], "correct_index": 1, "explanation": "A `LEFT JOIN` from `departments` keeps departments with no matching rows in `employees`."},
    {"id": "q-sql-m6", "skill": "SQL", "difficulty": "medium", "format": "code_understanding", "question": "Why does `WHERE col = NULL` return 0 rows in SQL?", "options": ["Syntax error", "NULL = NULL evaluates to UNKNOWN; use `IS NULL`", "NULL equals 0", "WHERE skips strings"], "correct_index": 1, "explanation": "SQL three-valued logic requires `IS NULL` rather than `= NULL`."},
    {"id": "q-sql-h5", "skill": "SQL", "difficulty": "hard", "format": "scenario", "question": "An order-payment update must deduct inventory and insert an order together or roll back both on failure. What should you use?", "options": ["Two separate autocommit queries", "An explicit database transaction (BEGIN / COMMIT / ROLLBACK)", "A VIEW", "A LEFT JOIN"], "correct_index": 1, "explanation": "Transactions ensure atomicity so partial updates are rolled back on error."},
    {"id": "q-sql-h6", "skill": "SQL", "difficulty": "hard", "format": "conceptual", "question": "When can adding too many indexes hurt write performance?", "options": ["Indexes speed up INSERTs", "Every INSERT/UPDATE/DELETE must also update all relevant indexes", "Indexes delete rows", "SELECT queries stop working"], "correct_index": 1, "explanation": "Write operations incur maintenance overhead for every index on the modified table."},

    {"id": "q-js-e5", "skill": "JavaScript", "difficulty": "easy", "format": "code_understanding", "question": "What does `[10, 20, 30].length` return?", "options": ["2", "3", "30", "undefined"], "correct_index": 1, "explanation": "The `.length` property returns the number of elements in the array."},
    {"id": "q-js-e6", "skill": "JavaScript", "difficulty": "easy", "format": "conceptual", "question": "Which method attaches a click handler to a DOM element?", "options": ["onClickEvent()", "addEventListener('click', fn)", "attach('click')", "listenClick(fn)"], "correct_index": 1, "explanation": "`addEventListener` registers event callbacks on DOM elements."},
    {"id": "q-js-m5", "skill": "JavaScript", "difficulty": "medium", "format": "code_understanding", "question": "What does `[1, 2, 3].filter(x => x > 1)` return?", "options": ["[1]", "[2, 3]", "true", "2"], "correct_index": 1, "explanation": "`filter()` returns a new array containing elements for which the predicate returns truthy."},
    {"id": "q-js-m6", "skill": "JavaScript", "difficulty": "medium", "format": "scenario", "question": "Typing into a search box fires an API call on every keystroke, causing older slow responses to overwrite newer ones. What fixes this?", "options": ["Using var instead of let", "Request sequence/AbortController + debouncing", "Removing async/await", "Reloading the page"], "correct_index": 1, "explanation": "Debouncing reduces calls and AbortController/sequence IDs ignore stale responses."},
    {"id": "q-js-h5", "skill": "JavaScript", "difficulty": "hard", "format": "code_understanding", "question": "What does `console.log(1); setTimeout(() => console.log(2), 0); Promise.resolve().then(() => console.log(3));` print?", "options": ["1, 2, 3", "1, 3, 2", "3, 1, 2", "2, 3, 1"], "correct_index": 1, "explanation": "Synchronous `1` runs first, then the microtask `3`, then the macrotask `2`."},
    {"id": "q-js-h6", "skill": "JavaScript", "difficulty": "hard", "format": "scenario", "question": "Why should `JSON.parse()` on untrusted input be wrapped in `try/catch`?", "options": ["It mutates prototypes", "Malformed JSON throws a SyntaxError that would crash the execution flow", "It is asynchronous", "It always returns null"], "correct_index": 1, "explanation": "`JSON.parse` throws synchronously on invalid JSON strings."},

    {"id": "q-dm-e5", "skill": "Digital Marketing", "difficulty": "easy", "format": "conceptual", "question": "What does Bounce Rate generally indicate on a landing page?", "options": ["Server uptime", "Share of sessions leaving without further interaction", "Total ad spend", "Email open rate"], "correct_index": 1, "explanation": "Bounce rate measures single-page/non-engaged visits."},
    {"id": "q-dm-e6", "skill": "Digital Marketing", "difficulty": "easy", "format": "conceptual", "question": "Which social metric tracks how many unique people saw a post?", "options": ["Reach", "CTR", "ROAS", "CPC"], "correct_index": 0, "explanation": "Reach counts unique viewers; impressions count total views including repeats."},
    {"id": "q-dm-m5", "skill": "Digital Marketing", "difficulty": "medium", "format": "scenario", "question": "An ad has high CTR (4%) but almost 0% landing-page conversions. Where is the likely bottleneck?", "options": ["Ad copy is invisible", "Mismatch between ad promise and landing page experience/offer", "Impressions are too low", "UTM tags are missing"], "correct_index": 1, "explanation": "High CTR means the ad attracts clicks; zero conversions point to landing-page UX, speed, or offer mismatch."},
    {"id": "q-dm-m6", "skill": "Digital Marketing", "difficulty": "medium", "format": "conceptual", "question": "Why is mobile page speed important for both SEO and paid ads?", "options": ["It reduces font size", "Slow pages increase drop-off and hurt Quality Score and Core Web Vitals", "Desktop users prefer slow pages", "It disables cookies"], "correct_index": 1, "explanation": "Page speed directly affects bounce rate, ad Quality Score, and search rankings."},
    {"id": "q-dm-h5", "skill": "Digital Marketing", "difficulty": "hard", "format": "scenario", "question": "Two campaigns target the exact same keywords in the same region within one account. What risk occurs?", "options": ["Free clicks", "Keyword cannibalization / internal bidding competition", "Higher organic rank", "Automatic UTM tagging"], "correct_index": 1, "explanation": "Overlapping targeting splits data and can complicate budget/auction control."},
    {"id": "q-dm-h6", "skill": "Digital Marketing", "difficulty": "hard", "format": "conceptual", "question": "What is cohort retention analysis used for in growth marketing?", "options": ["Counting page views once", "Tracking how groups acquired in the same period continue engaging or purchasing over time", "Checking DNS records", "Writing meta descriptions"], "correct_index": 1, "explanation": "Cohort analysis reveals whether product/channel changes improve long-term retention."},

    {"id": "q-fm-e5", "skill": "Financial Modeling", "difficulty": "easy", "format": "conceptual", "question": "What does EBITDA stand for?", "options": ["Earnings Before Interest, Taxes, Depreciation, and Amortization", "Equity Before Income Tax and Debt Assets", "Estimated Balance in Total Debt Accounts", "Earnings Based on Internal Tax Data"], "correct_index": 0, "explanation": "EBITDA measures operating profitability before financing, tax, and non-cash D&A."},
    {"id": "q-fm-e6", "skill": "Financial Modeling", "difficulty": "easy", "format": "conceptual", "question": "Which Excel function is commonly used to discount uneven cash flows at a fixed rate?", "options": ["SUMIF", "NPV", "VLOOKUP", "COUNTIF"], "correct_index": 1, "explanation": "`NPV(rate, value1, ...)` computes Net Present Value of periodic cash flows."},
    {"id": "q-fm-m5", "skill": "Financial Modeling", "difficulty": "medium", "format": "scenario", "question": "A company buys a Rs. 100 machine with cash (10-year straight-line depreciation). On Day 1, what happens to Total Assets?", "options": ["Increases by 100", "Cash drops 100 and PP&E rises 100 (net Total Assets unchanged)", "Equity drops 100", "Revenue rises 100"], "correct_index": 1, "explanation": "Exchanging one asset (Cash) for another (PP&E) leaves Total Assets unchanged on Day 1."},
    {"id": "q-fm-m6", "skill": "Financial Modeling", "difficulty": "medium", "format": "conceptual", "question": "What is Net Working Capital (NWC) in a DCF?", "options": ["Cash + Debt", "Non-cash Current Assets minus Non-debt Current Liabilities", "Total Equity", "Gross Profit"], "correct_index": 1, "explanation": "Operating NWC excludes cash and short-term debt to isolate operating cash tied up in receivables/inventory vs payables."},
    {"id": "q-fm-h5", "skill": "Financial Modeling", "difficulty": "hard", "format": "scenario", "question": "Why should historical inputs, assumptions, and calculated formulas be styled or separated cleanly in a model?", "options": ["To increase file size", "To make auditing assumptions and preventing accidental formula overwrites easy", "To hide errors", "To disable Excel recalculation"], "correct_index": 1, "explanation": "Separating inputs from formulas reduces modeling errors and speeds up review."},
    {"id": "q-fm-h6", "skill": "Financial Modeling", "difficulty": "hard", "format": "conceptual", "question": "When valuing a bank or financial institution, why is Dividend Discount / P/B often preferred over EV/EBITDA?", "options": ["Banks have no employees", "Interest and debt are core operating raw materials for banks, making EV/EBITDA ambiguous", "Banks never pay taxes", "Balance sheets are optional"], "correct_index": 1, "explanation": "For banks, financing is part of operations rather than a separate capital structure decision."},

    {"id": "q-hr-e5", "skill": "Talent Acquisition", "difficulty": "easy", "format": "conceptual", "question": "What is an Employee Referral Program?", "options": ["Outsourcing all hiring", "Encouraging current employees to recommend qualified candidates from their network", "Automated resume rejection", "Exit interviewing"], "correct_index": 1, "explanation": "Referral programs leverage employee networks to source vetted candidates."},
    {"id": "q-hr-e6", "skill": "Talent Acquisition", "difficulty": "easy", "format": "conceptual", "question": "What is the purpose of a pre-screening phone call?", "options": ["Final salary negotiation", "Quickly verifying baseline role alignment, availability, and mutual interest", "Conducting a 3-hour coding exam", "Signing the offer letter"], "correct_index": 1, "explanation": "Screening calls confirm basic alignment before scheduling full panel interviews."},
    {"id": "q-hr-m5", "skill": "Talent Acquisition", "difficulty": "medium", "format": "scenario", "question": "Multiple candidates decline offers citing unclear growth paths. What is the best evidence-based next step?", "options": ["Hide salary bands", "Review offer-decline feedback with hiring managers and clarify role progression during interviews", "Double the application form length", "Stop structured interviews"], "correct_index": 1, "explanation": "Addressing candidate-reported drop-off reasons directly improves offer acceptance."},
    {"id": "q-hr-m6", "skill": "Talent Acquisition", "difficulty": "medium", "format": "conceptual", "question": "What is an interview rubric?", "options": ["A list of office holidays", "A standardized scoring guide defining what strong, average, and weak answers look like", "A payroll spreadsheet", "An NDA template"], "correct_index": 1, "explanation": "Rubrics anchor interviewer ratings to observable criteria."},
    {"id": "q-hr-h5", "skill": "Talent Acquisition", "difficulty": "hard", "format": "scenario", "question": "A hiring pipeline has 200 applicants, 40 phone screens, 25 onsite interviews, and 1 offer. Where is the largest conversion drop?", "options": ["Applicants to screen", "Onsite interviews to offer (25 -> 1), suggesting misaligned screening criteria", "Offer to acceptance", "Sourcing volume"], "correct_index": 1, "explanation": "A 4% onsite-to-offer rate wastes panel time and indicates screening criteria do not match the hiring bar."},
    {"id": "q-hr-h6", "skill": "Talent Acquisition", "difficulty": "hard", "format": "conceptual", "question": "Why should candidates be informed of their application status promptly even when not selected?", "options": ["To increase server load", "Respectful candidate communication protects employer brand and trust", "To bypass compliance", "It reduces job board fees"], "correct_index": 1, "explanation": "Timely, respectful closure preserves candidate trust and future re-application interest."},

    # Java (18: 6 easy, 6 medium, 6 hard)
    {"id": "q-java-e1", "skill": "Java", "difficulty": "easy", "format": "conceptual", "question": "Which keyword is used to inherit a class in Java?", "options": ["implements", "extends", "inherits", "super"], "correct_index": 1, "explanation": "A class inherits from a superclass using `extends` (`implements` is for interfaces)."},
    {"id": "q-java-e2", "skill": "Java", "difficulty": "easy", "format": "conceptual", "question": "Which method is the entry point of a standalone Java application?", "options": ["public void start()", "public static void main(String[] args)", "static int run()", "void init()"], "correct_index": 1, "explanation": "The JVM invokes `public static void main(String[] args)` to start an application."},
    {"id": "q-java-e3", "skill": "Java", "difficulty": "easy", "format": "conceptual", "question": "Which primitive type stores a 64-bit integer in Java?", "options": ["int", "short", "long", "byte"], "correct_index": 2, "explanation": "`long` is a 64-bit signed integer; `int` is 32-bit."},
    {"id": "q-java-e4", "skill": "Java", "difficulty": "easy", "format": "code_understanding", "question": "What does `\"Skill\".equals(\"skill\")` evaluate to in Java?", "options": ["true", "false", "null", "Compilation error"], "correct_index": 1, "explanation": "`.equals()` is case-sensitive (`equalsIgnoreCase` ignores case)."},
    {"id": "q-java-e5", "skill": "Java", "difficulty": "easy", "format": "conceptual", "question": "Which keyword prevents a variable from being reassigned after initialization?", "options": ["const", "static", "final", "immutable"], "correct_index": 2, "explanation": "`final` marks a variable reference, method, or class as non-reassignable/non-overridable."},
    {"id": "q-java-e6", "skill": "Java", "difficulty": "easy", "format": "code_understanding", "question": "What is the default value of an uninitialized `boolean` field in a Java class?", "options": ["true", "false", "null", "0"], "correct_index": 1, "explanation": "Instance `boolean` fields default to `false`."},
    {"id": "q-java-m1", "skill": "Java", "difficulty": "medium", "format": "conceptual", "question": "Why should you compare Strings with `.equals()` rather than `==` in Java?", "options": ["`==` fails to compile on Strings", "`==` checks reference equality while `.equals()` checks character content", "`.equals()` is always faster", "`==` ignores case"], "correct_index": 1, "explanation": "`==` compares object memory references; `.equals()` compares actual string values."},
    {"id": "q-java-m2", "skill": "Java", "difficulty": "medium", "format": "conceptual", "question": "Which `Collection` implementation preserves insertion order and allows duplicates?", "options": ["HashSet", "TreeSet", "ArrayList", "HashMap"], "correct_index": 2, "explanation": "`ArrayList` is an ordered `List` that allows duplicate elements."},
    {"id": "q-java-m3", "skill": "Java", "difficulty": "medium", "format": "scenario", "question": "A loop concatenates 50,000 strings sequentially. Which class avoids creating O(n^2) intermediate String objects?", "options": ["StringTokenizer", "StringBuilder", "StringJoiner only", "char"], "correct_index": 1, "explanation": "`StringBuilder` uses a mutable character buffer, avoiding repeated immutable `String` allocations."},
    {"id": "q-java-m4", "skill": "Java", "difficulty": "medium", "format": "conceptual", "question": "What is the difference between a checked exception and an unchecked (`RuntimeException`) in Java?", "options": ["Checked exceptions must be declared or caught at compile time", "Unchecked exceptions cannot be caught", "Checked exceptions occur only in threads", "There is no difference"], "correct_index": 0, "explanation": "The Java compiler enforces `throws` or `try/catch` handling for checked exceptions."},
    {"id": "q-java-m5", "skill": "Java", "difficulty": "medium", "format": "code_understanding", "question": "What does `try (BufferedReader br = new BufferedReader(...))` guarantee?", "options": ["Automatic retry on IOException", "`br.close()` is called automatically when exiting the block", "Thread pooling", "Null safety"], "correct_index": 1, "explanation": "Try-with-resources closes `AutoCloseable` resources automatically."},
    {"id": "q-java-m6", "skill": "Java", "difficulty": "medium", "format": "conceptual", "question": "If two objects are equal according to `equals()`, what must be true of their `hashCode()`?", "options": ["They must differ", "They must return the same integer", "hashCode must be 0", "Only Strings need hashCode"], "correct_index": 1, "explanation": "The `equals`/`hashCode` contract requires equal objects to have equal hash codes for `HashMap`/`HashSet` correctness."},
    {"id": "q-java-h1", "skill": "Java", "difficulty": "hard", "format": "scenario", "question": "Multiple threads concurrently read and update a shared map in a backend service. Which implementation avoids `ConcurrentModificationException` and lock contention?", "options": ["HashMap", "TreeMap", "ConcurrentHashMap", "LinkedHashMap"], "correct_index": 2, "explanation": "`ConcurrentHashMap` provides thread-safe concurrent access with fine-grained locking/CAS."},
    {"id": "q-java-h2", "skill": "Java", "difficulty": "hard", "format": "conceptual", "question": "In Java Streams, what distinguishes an intermediate operation (like `filter`) from a terminal operation (like `collect`)?", "options": ["Intermediate operations are lazy and only execute when a terminal operation runs", "Terminal operations return a Stream", "Intermediate operations mutate the source list", "Streams execute in reverse"], "correct_index": 0, "explanation": "Stream pipelines are evaluated lazily when a terminal operation triggers traversal."},
    {"id": "q-java-h3", "skill": "Java", "difficulty": "hard", "format": "conceptual", "question": "What does the `volatile` keyword guarantee for a shared field across threads?", "options": ["Atomic increment (`x++`)", "Visibility of writes across threads and prevention of instruction reordering", "Mutual exclusion like `synchronized`", "Heap pinning"], "correct_index": 1, "explanation": "`volatile` ensures memory visibility across threads, though compound read-modify-write operations still need atomics or locks."},
    {"id": "q-java-h4", "skill": "Java", "difficulty": "hard", "format": "code_understanding", "question": "Why does `List<String>` NOT extend `List<Object>` in Java?", "options": ["Performance overhead", "Generics are invariant to preserve type safety against inserting non-Strings", "Type erasure forbids Object", "Lists are final"], "correct_index": 1, "explanation": "If `List<String>` were a subtype of `List<Object>`, you could insert an `Integer` into a `List<String>`."},
    {"id": "q-java-h5", "skill": "Java", "difficulty": "hard", "format": "scenario", "question": "A method may or may not find a user record. Which return type explicitly communicates possible absence without returning `null`?", "options": ["Void", "Optional<User>", "Future<User>", "Supplier<User>"], "correct_index": 1, "explanation": "`Optional<T>` models an explicit potentially-empty return value."},
    {"id": "q-java-h6", "skill": "Java", "difficulty": "hard", "format": "conceptual", "question": "Which garbage collection root keeps an object alive in the JVM?", "options": ["Unreferenced heap objects", "Active thread stacks, static fields, and JNI references", "WeakReference targets", "Finalized objects"], "correct_index": 1, "explanation": "Reachability from GC roots (thread stack locals, static fields, JNI refs) determines live objects."},
]


def get_supported_assessment_skills() -> list[str]:
    return sorted({q["skill"] for q in QUESTION_BANK})


def _canonicalize_skill(raw: str, term_to_skill: dict) -> str:
    clean = (raw or "").strip()
    if not clean:
        return ""
    hit = term_to_skill.get(clean.lower())
    return hit["label"] if hit else clean


def analyze_skill_gaps(
    profile: dict,
    analysis_doc: dict | None,
    assessment_evidence: dict[str, dict],
    role_name: str = "",
    job_doc: dict | None = None,
    role_requirements_map: dict | None = None,
) -> dict:
    """Compare confirmed skills + assessment evidence against a target role or selected job."""
    _, term_to_skill = get_skill_lookup()

    # Gather confirmed skills from profile + selected/active resume snapshot
    profile_skills = {_canonicalize_skill(s, term_to_skill) for s in (profile.get("skills") or []) if s}
    resume_skills = set()
    if analysis_doc:
        snap = analysis_doc.get("confirmed_snapshot") or analysis_doc.get("draft") or {}
        resume_skills = {_canonicalize_skill(s, term_to_skill) for s in (snap.get("skills") or []) if s}

    candidate_skills = {s for s in (profile_skills | resume_skills) if s}
    cand_lower = {s.lower(): s for s in candidate_skills}

    limitations = []
    source_label = ""
    industry = "General"
    required_skills = []
    preferred_skills = []

    if job_doc:
        source_label = f"{job_doc.get('title', 'Selected Job')} at {job_doc.get('company_name') or 'Employer'}"
        industry = job_doc.get("industry") or "General"
        required_skills = [_canonicalize_skill(s, term_to_skill) for s in (job_doc.get("required_skills") or []) if s]
        preferred_skills = [_canonicalize_skill(s, term_to_skill) for s in (job_doc.get("preferred_skills") or []) if s]
        if job_doc.get("is_partial_snippet"):
            limitations.append(
                "This external job listing provides a partial summary rather than a full job description; unlisted skills may still be expected."
            )
        if not required_skills and not preferred_skills:
            limitations.append(
                "No explicit skills were listed in this job summary. Readiness cannot be reliably calculated from missing job requirements."
            )
    else:
        chosen_role = (role_name or "").strip()
        active_roles = role_requirements_map if role_requirements_map is not None else ROLE_REQUIREMENTS
        if chosen_role in active_roles:
            spec = active_roles[chosen_role]
            source_label = chosen_role
            industry = spec["industry"]
            required_skills = list(spec["required_skills"])
            preferred_skills = list(spec["preferred_skills"])
        else:
            source_label = chosen_role or "Custom Target Role"
            # Infer industry-relevant baseline skills only if role matches known keywords
            rl = source_label.lower()
            matched_ind = "Software & IT"
            if any(k in rl for k in ("market", "seo", "brand", "sales")):
                matched_ind = "Marketing & Business"
            elif any(k in rl for k in ("financ", "account", "audit", "tax")):
                matched_ind = "Finance & Accounting"
            elif any(k in rl for k in ("hr", "human resource", "recruit", "talent")):
                matched_ind = "Human Resources"
            elif any(k in rl for k in ("clinic", "health", "medical", "pharma")):
                matched_ind = "Healthcare & Life Sciences"
            elif any(k in rl for k in ("mech", "cad", "plc", "manufactur", "engineer")):
                matched_ind = "Core Engineering"
            industry = matched_ind
            required_skills = [t["label"] for t in SKILL_TAXONOMY if t["industry"] == matched_ind][:4]
            preferred_skills = [t["label"] for t in SKILL_TAXONOMY if t["industry"] == matched_ind][4:6]
            limitations.append(
                f"Custom role '{source_label}' uses baseline {matched_ind} skills; attach a specific Job Explorer listing for exact job requirements."
            )

    if not analysis_doc:
        limitations.append("No resume analyzed yet; gap analysis is using your manually saved profile skills and assessments.")

    matching_skills = []
    needs_improvement = []
    missing_required = []
    missing_preferred = []

    def _classify_target(skill: str, priority: str):
        ev = assessment_evidence.get(skill)
        in_profile = skill.lower() in cand_lower
        if ev and ev.get("score_pct", 0) < 60:
            needs_improvement.append({
                "skill": skill,
                "priority": priority,
                "evidence_type": "assessment_low",
                "assessment_score": ev.get("score_pct"),
                "reason": f"Assessment score {ev.get('score_pct')}% indicates review needed.",
            })
        elif ev and ev.get("score_pct", 0) >= 60:
            matching_skills.append({
                "skill": skill,
                "priority": priority,
                "evidence_type": "assessment_verified",
                "assessment_score": ev.get("score_pct"),
                "proficiency": ev.get("proficiency_label"),
            })
        elif in_profile:
            ev_src = "resume" if skill.lower() in {r.lower() for r in resume_skills} else "profile"
            matching_skills.append({
                "skill": skill,
                "priority": priority,
                "evidence_type": ev_src,
                "assessment_score": None,
                "proficiency": "Self-reported / Resume",
            })
        else:
            entry = {"skill": skill, "priority": priority, "prerequisites": SKILL_PREREQUISITES.get(skill, [])}
            if priority == "required":
                missing_required.append(entry)
            else:
                missing_preferred.append(entry)

    for s in required_skills:
        _classify_target(s, "required")
    for s in preferred_skills:
        if s not in required_skills:
            _classify_target(s, "preferred")

    # Weighted readiness calculation (70 required, 30 preferred; normalized over applicable weights)
    app_weight = 0.0
    weighted_sum = 0.0
    if required_skills:
        req_hits = sum(1 for m in matching_skills if m["priority"] == "required")
        req_partial = sum(0.4 for n in needs_improvement if n["priority"] == "required")
        app_weight += 70.0
        weighted_sum += 70.0 * min(1.0, (req_hits + req_partial) / len(required_skills))
    if preferred_skills:
        pref_hits = sum(1 for m in matching_skills if m["priority"] == "preferred")
        pref_partial = sum(0.4 for n in needs_improvement if n["priority"] == "preferred")
        app_weight += 30.0
        weighted_sum += 30.0 * min(1.0, (pref_hits + pref_partial) / len(preferred_skills))

    readiness_score = round((weighted_sum / app_weight) * 100.0, 1) if app_weight > 0 else None

    return {
        "target_label": source_label,
        "industry": industry,
        "readiness_score": readiness_score,
        "required_skills_count": len(required_skills),
        "preferred_skills_count": len(preferred_skills),
        "matching_skills": matching_skills,
        "needs_improvement": needs_improvement,
        "missing_required": missing_required,
        "missing_preferred": missing_preferred,
        "confirmed_skills_count": len(candidate_skills),
        "limitations": limitations,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def generate_personalized_roadmap(
    target_label: str,
    gap_report: dict,
    completed_skills: set[str],
) -> list[dict]:
    """Topological prerequisite ordering (Kahn's algorithm) over missing & review skills."""
    targets = {}
    for item in gap_report.get("missing_required", []):
        targets[item["skill"]] = ("required", "Learn missing required skill")
    for item in gap_report.get("needs_improvement", []):
        targets[item["skill"]] = (item.get("priority", "required"), item.get("reason", "Strengthen via practice & reassessment"))
    for item in gap_report.get("missing_preferred", []):
        if item["skill"] not in targets:
            targets[item["skill"]] = ("preferred", "Optional skill to broaden role fit")

    # Include missing prerequisites needed to unlock target skills
    expanded = dict(targets)
    queue = deque(targets.keys())
    known_matching = {m["skill"] for m in gap_report.get("matching_skills", [])}
    while queue:
        sk = queue.popleft()
        for pre in SKILL_PREREQUISITES.get(sk, []):
            if pre not in expanded and pre not in known_matching and pre not in completed_skills:
                expanded[pre] = ("foundation", f"Prerequisite for {sk}")
                queue.append(pre)

    # Build DAG among expanded nodes
    indegree = {sk: 0 for sk in expanded}
    adj = defaultdict(list)
    for sk in expanded:
        for pre in SKILL_PREREQUISITES.get(sk, []):
            if pre in expanded and pre != sk:
                adj[pre].append(sk)
                indegree[sk] += 1

    # Priority ordering: foundation -> required -> preferred
    prio_rank = {"foundation": 0, "required": 1, "preferred": 2}
    ready = sorted([sk for sk, deg in indegree.items() if deg == 0], key=lambda s: (prio_rank.get(expanded[s][0], 3), s))
    ordered = []
    while ready:
        cur = ready.pop(0)
        ordered.append(cur)
        for nxt in adj[cur]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
                ready.sort(key=lambda s: (prio_rank.get(expanded[s][0], 3), s))

    # Cycle fallback (append any remaining nodes deterministically)
    for sk in sorted(expanded.keys()):
        if sk not in ordered:
            ordered.append(sk)

    milestones = []
    for idx, sk in enumerate(ordered, start=1):
        prio, reason = expanded[sk]
        is_done = sk in completed_skills
        milestones.append({
            "order": idx,
            "milestone_key": f"skill:{sk.lower().replace(' ', '-')}",
            "skill": sk,
            "priority": prio,
            "reason": reason,
            "prerequisites": [p for p in SKILL_PREREQUISITES.get(sk, []) if p in expanded],
            "status": "completed" if is_done else "not_started",
        })
    return milestones


def compute_company_industry_insights(jobs: list[dict], industry: str = "", company: str = "") -> dict:
    """Compute transparent, non-fabricated insights from genuine active jobs."""
    filtered = []
    il = (industry or "").strip().lower()
    cl = (company or "").strip().lower()
    for j in jobs:
        if il and (j.get("industry") or "").lower() != il:
            continue
        if cl and cl not in (j.get("company_name") or "").lower():
            continue
        filtered.append(j)

    sample_size = len(filtered)
    skill_counts = Counter()
    qual_counts = Counter()
    mode_counts = Counter()
    source_counts = Counter()
    latest_dt = None

    for j in filtered:
        source_counts[j.get("source") or "unknown"] += 1
        wm = j.get("work_mode") or "Not specified"
        mode_counts[wm] += 1
        edu = (j.get("education_requirement") or "").strip()
        if edu:
            qual_counts[edu] += 1
        for sk in set(j.get("required_skills") or []):
            skill_counts[sk] += 1
        dt = j.get("posted_at") or j.get("updated_at")
        if isinstance(dt, datetime):
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            if latest_dt is None or dt > latest_dt:
                latest_dt = dt

    top_skills = [
        {
            "skill": sk,
            "count": cnt,
            "share_pct": round((cnt / sample_size) * 100.0, 1) if sample_size else 0.0,
        }
        for sk, cnt in skill_counts.most_common(12)
    ]
    top_qualifications = [{"label": q, "count": c} for q, c in qual_counts.most_common(6)]
    work_modes = [{"mode": m, "count": c} for m, c in mode_counts.most_common()]

    limitations = [
        "Insights reflect only currently active listings stored in SkillBridge and should not be treated as a full national market forecast."
    ]
    if sample_size == 0:
        limitations.append("No matching active listings found for this filter. Try broadening the industry or company filter, or search Job Explorer first.")
    elif sample_size < 10:
        limitations.append(f"Small sample size ({sample_size} listings). Percentages may shift as more listings are added.")

    return {
        "industry": industry or "All Industries",
        "company": company or "All Companies",
        "sample_size": sample_size,
        "sources": dict(source_counts),
        "latest_listing_at": latest_dt.isoformat() if latest_dt else None,
        "top_skills": top_skills,
        "top_qualifications": top_qualifications,
        "work_modes": work_modes,
        "limitations": limitations,
    }


def suggest_career_roles(
    profile: dict,
    analysis_doc: dict | None,
    role_requirements_map: dict | None = None,
) -> list[dict]:
    """Suggest relevant career roles ranked by user's confirmed skills, resume, and stated goals."""
    _, term_to_skill = get_skill_lookup()
    profile_skills = {_canonicalize_skill(s, term_to_skill) for s in (profile.get("skills") or []) if s}
    resume_skills = set()
    if analysis_doc:
        snap = analysis_doc.get("confirmed_snapshot") or analysis_doc.get("draft") or {}
        resume_skills = {_canonicalize_skill(s, term_to_skill) for s in (snap.get("skills") or []) if s}
    cand_lower = {s.lower() for s in (profile_skills | resume_skills) if s}
    goal_text = " ".join(
        [r for r in (profile.get("target_roles") or []) if r != "Other"] + [profile.get("other_role") or ""]
    ).lower()
    pref_inds = {i.lower() for i in (profile.get("preferred_industries") or [])}

    active_roles = role_requirements_map if role_requirements_map is not None else ROLE_REQUIREMENTS
    suggestions = []
    for role_name, spec in active_roles.items():
        req = spec["required_skills"]
        matched = [s for s in req if s.lower() in cand_lower]
        goal_hit = role_name.lower() in goal_text or any(w in goal_text for w in role_name.lower().split() if len(w) > 3)
        ind_hit = spec["industry"].lower() in pref_inds
        score = len(matched) * 10 + (15 if goal_hit else 0) + (8 if ind_hit else 0)
        reasons = []
        if matched:
            reasons.append(f"Matches {len(matched)}/{len(req)} core skills ({', '.join(matched[:3])})")
        if goal_hit:
            reasons.append("Aligned with your career goals")
        if ind_hit:
            reasons.append(f"Matches your {spec['industry']} interest")
        if not reasons:
            reasons.append(f"Explore {spec['industry']} path")
        suggestions.append({
            "role": role_name,
            "industry": spec["industry"],
            "matched_count": len(matched),
            "total_required": len(req),
            "reason": "; ".join(reasons),
            "_rank": score,
        })
    suggestions.sort(key=lambda x: (-x["_rank"], x["role"]))
    for s in suggestions:
        s.pop("_rank", None)
    return suggestions


def ensure_career_dev_catalog(db):
    """Idempotently seed expandable MongoDB collections ($setOnInsert preserves any DB/admin additions)."""
    if db is None:
        return
    now = datetime.now(timezone.utc)
    for role_name, spec in ROLE_REQUIREMENTS.items():
        db.role_requirements.update_one(
            {"role_key": role_name.lower()},
            {
                "$setOnInsert": {
                    "role_key": role_name.lower(),
                    "role_name": role_name,
                    "industry": spec["industry"],
                    "required_skills": spec["required_skills"],
                    "preferred_skills": spec["preferred_skills"],
                    "active": True,
                    "created_at": now,
                }
            },
            upsert=True,
        )
    for res in LEARNING_CATALOG:
        db.learning_resources.update_one(
            {"id": res["id"]},
            {
                "$setOnInsert": {
                    **res,
                    "skill_normalized": res["skill"].lower(),
                    "active": True,
                    "created_at": now,
                }
            },
            upsert=True,
        )
    for q in QUESTION_BANK:
        db.questions.update_one(
            {"id": q["id"]},
            {
                "$setOnInsert": {
                    **q,
                    "skill_normalized": q["skill"].lower(),
                    "format": q.get("format", "conceptual"),
                    "reviewed": True,
                    "active": True,
                    "created_at": now,
                }
            },
            upsert=True,
        )
