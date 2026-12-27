import re

SKILLS = ["python","java","c","c++","javascript","html","css","bootstrap","ajax","xml","react","angular","nodejs","expressjs",
          "mysql","mongodb","oracle","sql server","spring","springboot","hibernate","jdbc","jsp","servlet","struts",
          "tensorflow","machine learning","deep learning","nlp","selenium","jira","php","django"]
ALIASES = {"node.js": "nodejs", "express.js": "expressjs", "spring boot": "springboot", "react.js": "react", "reactjs": "react"}

def extract_skills(text):
    """Return whole-word skills as a comma-separated string."""
    text = re.sub(r"\s+", " ", text.lower())
    for old, new in ALIASES.items():
        text = text.replace(old, new)
    return ",".join(s for s in SKILLS if re.search(rf"(?<![a-z0-9+#]){re.escape(s)}(?![a-z0-9+#])", text))
