"""PrimeLettre — génération de lettres de motivation aux standards internationaux.

La lettre produite suit la structure attendue par les recruteurs :

- coordonnées de l'expéditeur ;
- coordonnées du destinataire ;
- lieu et date ;
- objet clair ;
- formule d'appel ;
- paragraphe d'introduction (poste visé et intention) ;
- paragraphe de preuves (compétences et réalisations vérifiables) ;
- paragraphe de motivation (entreprise, secteur, valeur ajoutée) ;
- paragraphe de clôture (disponibilité, demande d'entretien) ;
- formule de politesse et signature.

Aucune information n'est inventée : seules les données fournies sont utilisées.
Les champs manquants sont signalés dans ``warnings`` et, le cas échéant,
remplacés par des repères à compléter (entre crochets).
"""

from datetime import date
from typing import Any

from .job_families import detect_job_family, family_id_for, get_job_family
from .llm_adapter import try_llm_json
from .primematch import normalize_token

MONTHS_FR = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]

MONTHS_EN = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def _format_date(value: date | None, language: str) -> str:
    value = value or date.today()
    if language == "en":
        return f"{MONTHS_EN[value.month - 1]} {value.day}, {value.year}"
    return f"{value.day} {MONTHS_FR[value.month - 1]} {value.year}"


def _clean(value: Any) -> str:
    return str(value or "").strip()


_FRENCH_ELISION = "aeiouyàâäéèêëîïôöùûüœh"


def _de(phrase: str) -> str:
    """Renvoie « de X » ou « d'X » selon l'initiale (élision française)."""
    phrase = _clean(phrase)
    if phrase and phrase[0].lower() in _FRENCH_ELISION:
        return f"d'{phrase}"
    return f"de {phrase}"


def _join_list(items: list[str], language: str) -> str:
    items = [item for item in items if item]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if language == "en":
        return ", ".join(items[:-1]) + " and " + items[-1]
    return ", ".join(items[:-1]) + " et " + items[-1]


def _dedupe(items: list[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        key = normalize_token(item)
        if key and key not in seen:
            seen.add(key)
            result.append(item)
    return result


def _extract_company(opportunity, company_name: str, company_sector: str, company_city: str, company_description: str):
    company = getattr(opportunity, "company", None) if opportunity is not None else None
    return {
        "name": _clean(company_name) or _clean(getattr(company, "name", "")),
        "sector": _clean(company_sector) or _clean(getattr(company, "sector", "")),
        "city": _clean(company_city) or _clean(getattr(company, "city", "")),
        "country": _clean(getattr(company, "country", "")),
        "description": _clean(company_description) or _clean(getattr(company, "description", "")),
    }


def _llm_polish_paragraphs(
    *,
    language: str,
    role: str,
    company: dict,
    skills: list[str],
    matched: list[str],
    years: int,
    headline: str,
    bio: str,
    motivation: str,
    availability: str,
    paragraphs: list[str],
) -> list[str] | None:
    """Affinage Gemini optionnel du corps de lettre, sans inventer de faits."""
    llm = try_llm_json(
        "Tu es PrimeLettre sur Prime Job (plateforme emploi/stages/services au Cameroun et en Afrique). "
        "Réécris le corps d'une lettre de motivation déjà structuré. "
        "Conserve exclusivement les faits fournis : n'ajoute ni diplôme, ni expérience, ni résultat, ni information sur l'entreprise. "
        "Garde la même langue que la lettre, un ton sobre et professionnel, et exactement le même nombre de paragraphes (3 à 5). "
        "Retourne uniquement un JSON avec la clé paragraphs (liste de strings).",
        f"Langue : {language}. Poste visé : {role}. Entreprise : {company.get('name', '')} "
        f"({company.get('sector', '')}, {company.get('city', '')}). "
        f"Profil : {headline}. Années d'expérience : {years}. "
        f"Compétences : {', '.join(skills) or 'aucune'}. "
        f"Compétences de l'offre déjà couvertes : {', '.join(matched) or 'aucune'}. "
        f"Bio : {bio}. Motivation déclarée : {motivation}. Disponibilité : {availability}.\n"
        f"Paragraphes initiaux :\n" + "\n\n".join(paragraphs),
    )
    if not llm:
        return None
    raw = llm.get("paragraphs")
    if not isinstance(raw, list):
        return None
    polished = [str(item).strip() for item in raw if str(item).strip()]
    if not (3 <= len(polished) <= 5) or len(polished) != len(paragraphs):
        return None
    if sum(len(p.split()) for p in polished) > 360:
        return None
    return polished


def generate_cover_letter(
    *,
    candidate_name: str = "",
    candidate_email: str = "",
    candidate_phone: str = "",
    candidate_city: str = "",
    headline: str = "",
    bio: str = "",
    years_of_experience: int = 0,
    skills: list | None = None,
    experiences: list | None = None,
    target_role: str = "",
    company_name: str = "",
    company_sector: str = "",
    company_city: str = "",
    company_description: str = "",
    recipient_name: str = "",
    job_family_id: str = "",
    opportunity=None,
    language: str = "fr",
    availability: str = "",
    motivation: str = "",
    letter_date: date | None = None,
) -> dict:
    """Génère une lettre de motivation cohérente et conforme aux usages.

    ``language`` accepte ``"fr"`` (défaut) ou ``"en"``. Le résultat contient le
    texte complet (``full_text``), les blocs séparés (``paragraphs``) et des
    conseils (``tips``) ainsi que les champs manquants (``warnings``).
    """
    language = (language or "fr").lower()
    if language not in {"fr", "en"}:
        language = "fr"

    skills = [_clean(s) for s in (skills or []) if _clean(s)]
    experiences = experiences or []
    warnings = []

    role = _clean(target_role) or _clean(getattr(opportunity, "title", ""))
    company = _extract_company(opportunity, company_name, company_sector, company_city, company_description)

    if job_family_id:
        family = get_job_family(job_family_id)
    else:
        family = detect_job_family(
            role,
            company["sector"],
            _clean(getattr(opportunity, "domain", "")),
            headline,
            bio,
        )
    family_id = family_id_for(family)

    # Compétences attendues par l'offre, pour appuyer la candidature.
    required = []
    if opportunity is not None:
        required = [skill.name for skill in opportunity.required_skills.all()]
    matched = [skill for skill in required if normalize_token(skill) in {normalize_token(s) for s in skills}]
    highlighted = _dedupe(matched + skills)[:6]

    latest_title = ""
    for exp in experiences:
        if isinstance(exp, dict):
            latest_title = _clean(exp.get("title") or exp.get("role") or exp.get("position"))
        elif isinstance(exp, str) and not latest_title:
            latest_title = ""
        if latest_title:
            break

    # Contrôle des informations indispensables.
    if not candidate_name:
        warnings.append("Le nom du candidat est manquant : la signature sera incomplète.")
        candidate_name = "[Votre nom complet]"
    if not role:
        warnings.append("Le poste visé est manquant : précisez l'intitulé exact de l'offre.")
        role = "[intitulé du poste]"
    if not company["name"]:
        warnings.append("Le nom de l'entreprise est manquant : ajoutez-le pour personnaliser la lettre.")
        company["name"] = "[Nom de l'entreprise]"
    if not candidate_email and not candidate_phone:
        warnings.append("Aucune coordonnée de contact : ajoutez au moins un e-mail ou un téléphone.")
    if not highlighted:
        warnings.append("Aucune compétence renseignée : la lettre restera générale.")

    greeting = _clean(recipient_name) or ("Madame, Monsieur," if language == "fr" else "Dear Hiring Manager,")

    if language == "en":
        subject = f"Application for the position of {role}"
        paragraphs = _english_paragraphs(
            candidate_name=candidate_name,
            role=role,
            company=company,
            family=family,
            years=years_of_experience,
            skills=highlighted,
            required=matched,
            latest_title=latest_title,
            bio=bio,
            availability=availability,
            motivation=motivation,
        )
        closing = "Thank you for considering my application. I would be glad to discuss how my profile can contribute to your team."
        formula = "Yours sincerely,"
        place_line = candidate_city
        structure_labels = {
            "sender": "Sender",
            "recipient": "Recipient",
            "date": "Date and place",
            "subject": "Subject",
            "greeting": "Salutation",
            "body": "Body",
            "closing": "Closing",
            "signature": "Signature",
        }
    else:
        subject = f"Candidature au poste {_de(role)}"
        paragraphs = _french_paragraphs(
            candidate_name=candidate_name,
            role=role,
            company=company,
            family=family,
            years=years_of_experience,
            skills=highlighted,
            required=matched,
            latest_title=latest_title,
            bio=bio,
            availability=availability,
            motivation=motivation,
        )
        closing = (
            "Je vous remercie de l'attention portée à ma candidature et me tiens à votre "
            "disposition pour un entretien afin de vous exposer plus en détail ma motivation."
        )
        formula = "Je vous prie d'agréer, Madame, Monsieur, l'expression de mes salutations distinguées."
        place_line = candidate_city
        structure_labels = {
            "sender": "Expéditeur",
            "recipient": "Destinataire",
            "date": "Lieu et date",
            "subject": "Objet",
            "greeting": "Formule d'appel",
            "body": "Corps de la lettre",
            "closing": "Formule de politesse",
            "signature": "Signature",
        }

    ai_polished = False
    polished = _llm_polish_paragraphs(
        language=language,
        role=role,
        company=company,
        skills=highlighted,
        matched=matched,
        years=years_of_experience,
        headline=headline,
        bio=bio,
        motivation=motivation,
        availability=availability,
        paragraphs=paragraphs,
    )
    if polished:
        paragraphs = polished
        ai_polished = True

    sender_lines = [candidate_name]
    if headline:
        sender_lines.append(_clean(headline))
    if candidate_phone:
        sender_lines.append(candidate_phone)
    if candidate_email:
        sender_lines.append(candidate_email)
    if candidate_city:
        sender_lines.append(candidate_city)

    recipient_lines = [company["name"]]
    if company["city"]:
        recipient_lines.append(company["city"] + (f", {company['country']}" if company["country"] else ""))
    if recipient_name:
        recipient_lines.insert(0, f"À l'attention de {recipient_name}")

    date_line = ", le ".join(part for part in [place_line, _format_date(letter_date, language)] if part)
    if language == "en":
        date_line = ", ".join(part for part in [place_line, _format_date(letter_date, language)] if part)

    signature = candidate_name

    full_lines = []
    full_lines.append(sender_lines[0])
    full_lines.extend(sender_lines[1:])
    full_lines.append("")
    full_lines.extend(recipient_lines)
    full_lines.append("")
    full_lines.append(date_line)
    full_lines.append("")
    full_lines.append(("Subject: " if language == "en" else "Objet : ") + subject)
    full_lines.append("")
    full_lines.append(greeting)
    full_lines.append("")
    for paragraph in paragraphs:
        full_lines.append(paragraph)
        full_lines.append("")
    full_lines.append(closing)
    full_lines.append("")
    full_lines.append(formula)
    full_lines.append("")
    full_lines.append(signature)

    full_text = "\n".join(full_lines).strip()

    structure = [
        {"label": structure_labels["sender"], "content": "\n".join(sender_lines)},
        {"label": structure_labels["recipient"], "content": "\n".join(recipient_lines)},
        {"label": structure_labels["date"], "content": date_line},
        {"label": structure_labels["subject"], "content": subject},
        {"label": structure_labels["greeting"], "content": greeting},
        {"label": structure_labels["body"], "content": "\n\n".join(paragraphs)},
        {"label": structure_labels["closing"], "content": closing + "\n\n" + formula},
        {"label": structure_labels["signature"], "content": signature},
    ]

    tips = (
        [
            "Relisez la lettre et remplacez les informations entre crochets par vos données réelles.",
            "Adaptez le paragraphe de motivation à l'entreprise : un élément concret (projet, valeurs, actualité) fait la différence.",
            "Restez sur une page maximum et gardez un ton sobre, confiant et vérifiable.",
        ]
        if language == "fr"
        else [
            "Proofread the letter and replace bracketed placeholders with your real details.",
            "Tailor the motivation paragraph with one concrete, verifiable fact about the company.",
            "Keep it to one page and use a sober, confident tone.",
        ]
    )

    return {
        "language": language,
        "job_family": {"id": family_id, "label": family["label"]},
        "target_role": role,
        "company": company,
        "subject": subject,
        "greeting": greeting,
        "sender": {
            "name": candidate_name,
            "headline": headline,
            "email": candidate_email,
            "phone": candidate_phone,
            "city": candidate_city,
        },
        "recipient": {
            "name": recipient_name,
            "company": company["name"],
            "city": company["city"],
        },
        "date": _format_date(letter_date, language),
        "place": place_line,
        "paragraphs": paragraphs,
        "closing": closing,
        "formula": formula,
        "signature": signature,
        "structure": structure,
        "full_text": full_text,
        "word_count": len(full_text.split()),
        "tips": tips,
        "warnings": warnings,
        "ai_polished": ai_polished,
    }


def _french_paragraphs(
    *,
    candidate_name: str,
    role: str,
    company: dict,
    family: dict,
    years: int,
    skills: list[str],
    required: list[str],
    latest_title: str,
    bio: str,
    availability: str,
    motivation: str,
) -> list[str]:
    company_name = company["name"]
    intro = (
        f"C'est avec un vif intérêt que je vous adresse ma candidature au poste {_de(role)} "
        f"au sein {_de(company_name)}."
    )
    if years:
        plural = "ans" if years > 1 else "an"
        intro += f" Fort(e) de {years} {plural} d'expérience, je souhaite mettre mon parcours au service de votre équipe."
    elif latest_title:
        intro += f" Mon expérience de {latest_title} m'a permis de développer des compétences directement utiles à ce poste."
    else:
        intro += " Mon parcours et ma motivation m'ont conduit(e) à m'intéresser particulièrement à cette opportunité."

    evidence_parts = []
    if skills:
        evidence_parts.append(
            f"Mon parcours m'a permis de consolider des compétences en {_join_list(skills, 'fr')}."
        )
    if required:
        evidence_parts.append(
            f"Ces acquis répondent aux exigences de votre offre, notamment en {_join_list(required, 'fr')}."
        )
    evidence_parts.append(
        "J'attache une grande importance à un travail rigoureux, documenté et orienté résultats, "
        "et je veille à mesurer l'impact de chaque action menée."
    )
    if bio:
        evidence_parts.append(bio.rstrip(".") + ".")
    evidence = " ".join(part for part in evidence_parts if part)

    if company["description"]:
        company_hook = (
            f"L'activité {_de(company_name)}"
            + (f" dans le secteur {company['sector']}" if company["sector"] else "")
            + " retient particulièrement mon attention. "
            + company["description"].rstrip(".")
            + "."
        )
    elif company["sector"]:
        company_hook = (
            f"Le positionnement {_de(company_name)} dans le secteur {company['sector']} "
            "correspond à l'environnement dans lequel je souhaite m'investir durablement."
        )
    else:
        company_hook = (
            f"Rejoindre {company_name} représente pour moi l'opportunité de contribuer "
            "à des projets exigeants, au sein d'une équipe dont je partage les standards de qualité."
        )

    value = family.get("value", "")
    motivation_text = (
        f"{company_hook} {value} "
        "Je suis convaincu(e) que mon profil peut apporter une contribution concrète et durable à vos objectifs."
    )
    if motivation.strip():
        motivation_text += " " + motivation.strip().rstrip(".") + "."

    closing = (
        "Disponible "
        + (availability.lower() if availability else "rapidement")
        + ", je serais heureux(se) de vous exposer ma motivation plus en détail lors d'un entretien."
    )

    return [intro, evidence, motivation_text, closing]


def _english_paragraphs(
    *,
    candidate_name: str,
    role: str,
    company: dict,
    family: dict,
    years: int,
    skills: list[str],
    required: list[str],
    latest_title: str,
    bio: str,
    availability: str,
    motivation: str,
) -> list[str]:
    company_name = company["name"]
    intro = (
        f"I am writing to express my interest in the {role} position at {company_name}."
    )
    if years:
        plural = "years" if years > 1 else "year"
        intro += f" With {years} {plural} of experience, I am eager to bring my background to your team."
    elif latest_title:
        intro += f" My experience as {latest_title} has equipped me with skills directly relevant to this role."
    else:
        intro += " My background and motivation make this opportunity a strong fit for my career goals."

    evidence_parts = []
    if skills:
        evidence_parts.append(f"I have developed solid skills in {_join_list(skills, 'en')}.")
    if required:
        evidence_parts.append(
            f"These strengths align closely with your requirements, particularly in {_join_list(required, 'en')}."
        )
    evidence_parts.append(
        "I value rigorous, well-documented work and measurable results, and I make sure every action is assessed for impact."
    )
    if bio:
        evidence_parts.append(bio.rstrip(".") + ".")
    evidence = " ".join(part for part in evidence_parts if part)

    if company["description"]:
        company_hook = (
            f"I am particularly drawn to {company_name}"
            + (f" and its work in {company['sector']}" if company["sector"] else "")
            + ". "
            + company["description"].rstrip(".")
            + "."
        )
    elif company["sector"]:
        company_hook = (
            f"{company_name}'s positioning in {company['sector']} matches the environment "
            "in which I want to build lasting impact."
        )
    else:
        company_hook = (
            f"Joining {company_name} would give me the opportunity to contribute to demanding "
            "projects alongside a team that shares high standards of quality."
        )

    value = family.get("value", "")
    motivation_text = (
        f"{company_hook} {value} "
        "I am confident that my profile can make a concrete and lasting contribution to your goals."
    )
    if motivation.strip():
        motivation_text += " " + motivation.strip().rstrip(".") + "."

    closing = (
        "I am available "
        + (availability.lower() if availability else "at short notice")
        + " and would welcome the opportunity to discuss my motivation in an interview."
    )

    return [intro, evidence, motivation_text, closing]
