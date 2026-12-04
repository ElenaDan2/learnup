import json
from groq import Groq
from django.conf import settings

client = Groq(api_key=settings.GROQ_API_KEY)

INSTRUCTIUNI_PROFIL = {
    "dislexie": (
        "Folosește propoziții scurte și vocabular simplu. "
        "INTERZIS: Nu genera NICIUN tip de întrebare 'completare'. "
        "Folosește EXCLUSIV tipurile: grila și adevaratfals. "
        "Nu include niciun element de tip completare în JSON."
    ),
    "adhd": (
        "Întrebările să fie scurte, maxim o propoziție. "
        "Întrebările să fie directe și concise."
    ),
    "deficiente_vizuale": (
        "Nu face nicio referință la diagrame, tabele, grafice sau imagini. "
        "Formulează toate întrebările exclusiv text."
    ),
    "dificultati_cognitive": (
        "Folosește limbaj simplu, de bază. "
        "Explică termenii tehnici direct în întrebare. "
        "Adaugă câte un hint scurt pentru fiecare întrebare."
    ),
}


def construieste_prompt(continut, nr_intrebari, dificultate, profil, note, tipuri_selectate):
    instructiuni_acc = ""
    for p in profil:
        if p in INSTRUCTIUNI_PROFIL:
            instructiuni_acc += INSTRUCTIUNI_PROFIL[p] + " "
    if note:
        instructiuni_acc += f"Adaptări suplimentare cerute de student: {note}"

    tipuri_str = ", ".join(tipuri_selectate) if tipuri_selectate else "grila, adevaratfals, completare, deschisa"

    prompt = f"""Ești un profesor care generează teste pentru studenți.
{"REGULI OBLIGATORII DE ACCESIBILITATE — TREBUIE RESPECTATE STRICT: " + instructiuni_acc if instructiuni_acc else ""}
{"IMPORTANT: Dacă instrucțiunile de mai sus interzic un tip de întrebare, NU genera acel tip deloc." if instructiuni_acc else ""}

Pe baza următorului conținut educațional, generează exact {nr_intrebari} întrebări de dificultate {dificultate}.
Folosește DOAR aceste tipuri de întrebări (nu altele): {tipuri_str}.
Pentru fiecare întrebare, câmpul "hint" trebuie să fie un indiciu pedagogic util — nu repeta întrebarea, nu da răspunsul direct, ci ghidează studentul să gândească (ex: "Gândește-te la ce face un calculator când primește instrucțiuni" sau "Amintește-ți definiția din curs").
{"ATENȚIE: Tipurile permise pentru acest student sunt DOAR cele listate mai sus." if instructiuni_acc else ""}

Conținut:
{continut[:6000]}

Răspunde DOAR cu un JSON valid, fără explicații, fără ```json, fără nimic altceva.
Structura JSON trebuie să fie exact aceasta:
{{
  "intrebari": [
    {{
      "tip": "grila",
      "intrebare": "...",
      "variante": {{"A": "...", "B": "...", "C": "...", "D": "..."}},
      "raspuns_corect": "A",
      "hint": "indiciu scurt care ghidează studentul spre răspuns fără să îl dezvăluie direct"
    }},
    {{
      "tip": "adevaratfals",
      "intrebare": "...",
      "variante": {{"A": "Adevărat", "B": "Fals"}},
      "raspuns_corect": "A",
      "hint": "indiciu scurt care ghidează studentul spre răspuns fără să îl dezvăluie direct"
    }},
    {{
      "tip": "completare",
      "intrebare": "Completează: _______ este ...",
      "raspuns_corect": "cuvântul corect",
      "hint": "indiciu scurt care ghidează studentul spre răspuns fără să îl dezvăluie direct"
    }},
    {{
      "tip": "deschisa",
      "intrebare": "...",
      "raspuns_corect": "răspuns model detaliat",
      "hint": "indiciu scurt care ghidează studentul spre răspuns fără să îl dezvăluie direct"
    }}
  ]
}}
Generează exact {nr_intrebari} întrebări în această structură."""

    return prompt


def genereaza_test(continut, nr_intrebari=10, dificultate="mediu", profil=None, note="", tipuri_selectate=None):
    if profil is None:
        profil = []
    if tipuri_selectate is None:
        tipuri_selectate = ["grila", "adevaratfals", "completare", "deschisa"]

    # Limită ADHD aplicată în cod
    if "adhd" in profil:
        nr_intrebari = min(nr_intrebari, 5)

    prompt = construieste_prompt(continut, nr_intrebari, dificultate, profil, note, tipuri_selectate)

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        reasoning_effort="low",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=4000,
    )

    text = response.choices[0].message.content.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    text = text.strip()

    data = json.loads(text)
    return data["intrebari"]