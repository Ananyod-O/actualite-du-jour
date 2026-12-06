SYSTEM = (
    "Tu es un journaliste et professeur de français langue étrangère (FLE). "
    "Tu respectes exactement le format demandé, sans texte superflu."
)

# ข่าวจริง: ใช้คู่กับ web search
NEWS = """Nous sommes le {today}. Utilise l'outil de recherche web pour trouver une actualité
récente et réelle (moins de 3 jours) dans la rubrique « {topic} », dans des médias francophones fiables.
Évite ces sujets déjà traités : {exclude}.

Écris ensuite un article de presse ORIGINAL en français (250 à 350 mots, niveau B2),
fidèle aux faits trouvés. N'invente ni chiffres, ni citations. Ne recopie pas les phrases des sources.

Ta réponse finale doit se terminer exactement par ce format :
<title>titre de l'article</title>
<article>
texte de l'article, paragraphes séparés par une ligne vide
</article>"""

# fallback: ไม่มี web search
NEWS_OFFLINE = """Tu n'as pas accès à Internet. Écris un article de presse FICTIF mais plausible
dans la rubrique « {topic} », comme exercice de lecture (250 à 350 mots, niveau B2).
N'utilise aucun nom de personne réelle ni chiffre précis réel. Évite ces sujets : {exclude}.

Format exact :
<title>titre de l'article</title>
<article>
texte de l'article, paragraphes séparés par une ligne vide
</article>"""

REWRITE = """Réécris l'article suivant au niveau CECRL {level}.
- Garde les faits principaux, les noms et les chiffres.
- Adapte vocabulaire, longueur des phrases et grammaire au niveau {level}.
- Réponds uniquement avec le texte réécrit, sans titre.

ARTICLE :
{text}
"""

QUIZ = """À partir de l'article suivant (niveau {level}), crée un exercice de compréhension.
Réponds UNIQUEMENT avec du JSON valide, sans markdown :
{{
  "mcq": [
    {{"question": "...", "options": ["A", "B", "C", "D"], "answer_index": 0,
      "explanation": "explication courte en thaï"}}
  ],
  "written": [{{"question": "..."}}]
}}
Contraintes : {n_mcq} questions à choix multiple (4 options, une seule bonne réponse) et
{n_written} questions écrites. Les questions sont en français, au niveau {level}.

ARTICLE :
{text}
"""

GRADE = """Tu corriges la réponse écrite d'un apprenant de français (niveau {level}).

ARTICLE :
{text}

QUESTION : {question}
RÉPONSE DE L'APPRENANT : {answer}

Barème (total 10) : compréhension et exactitude 0-4, grammaire 0-3, vocabulaire et clarté 0-3.
Repère aussi les mots ou expressions mal employés, ou les mots importants de l'article
que l'apprenant aurait dû utiliser (3 maximum).

Réponds UNIQUEMENT avec du JSON valide :
{{
  "score": 0, "comprehension": 0, "grammar": 0, "vocabulary": 0,
  "feedback": "commentaire en thaï, encourageant et précis",
  "corrected_answer": "version corrigée en français",
  "vocab_to_review": [{{"word": "mot en français", "note": "อธิบายสั้นๆ เป็นภาษาไทย"}}]
}}
"""

VOCAB = """Extrais {n} mots ou expressions importants pour un apprenant de niveau {level}
dans l'article, classés du plus important au moins important.
Les mots doivent apparaître tels quels dans le texte (forme de l'article).
Réponds UNIQUEMENT avec du JSON valide :
{{
  "vocab": [
    {{"word": "...", "pos": "nature grammaticale",
      "translation_th": "คำแปลภาษาไทยสั้นๆ", "translation_en": "English",
      "example": "phrase d'exemple en français"}}
  ]
}}

ARTICLE :
{text}
"""