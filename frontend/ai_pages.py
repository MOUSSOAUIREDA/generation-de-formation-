import html
import re

import requests
import streamlit as st
import streamlit.components.v1 as components


def extract_svg_explanation(svg_code: str) -> str:
    match = re.search(
        r'<desc id="pedagogical-explanation">(.*?)</desc>',
        svg_code or "",
        re.DOTALL,
    )
    if not match:
        return ""
    return html.unescape(match.group(1)).strip()


def render_svg_visual(svg_code: str):
    match = re.search(r'viewBox="0 0 \d+ (\d+(?:\.\d+)?)"', svg_code or "")
    svg_h = int(float(match.group(1))) if match else 420
    frame_h = max(280, min(900, int(svg_h * 0.95) + 24))
    components.html(
        f'<div style="width:100%;overflow-x:auto;">{svg_code}</div>',
        height=frame_h,
        scrolling=False,
    )


def render_lesson_visual_section(
    *,
    lesson: dict,
    organization_id: str,
    course_id: str,
    module_id: str,
    lesson_id: str,
    is_admin: bool,
    api_post,
    show_api_error,
):
    visual_svg = lesson.get("visual_svg")
    if visual_svg and visual_svg.strip():
        st.markdown("#### Schéma visuel pédagogique")
        render_svg_visual(visual_svg)
        explanation = extract_svg_explanation(visual_svg)
        if explanation:
            st.markdown(
                f'<div style="background:#ecf3f2;border:1px solid #c4d7d5;border-radius:8px;'
                f'padding:10px 14px;margin:8px 0 12px 0;font-size:0.9rem;color:#191918;">'
                f'<strong style="color:#1d4e4a;">Explication du schéma :</strong> {html.escape(explanation)}'
                f'</div>',
                unsafe_allow_html=True,
            )
        dl_col, regen_col = st.columns([1.2, 1.2])
        with dl_col:
            st.download_button(
                "Télécharger le schéma (.svg)",
                data=visual_svg.encode("utf-8"),
                file_name=f"schema_lecon_{lesson.get('position', 1)}.svg",
                mime="image/svg+xml",
                key=f"dl_svg_{lesson_id}",
            )
        if is_admin:
            with regen_col:
                if st.button("Régénérer le schéma visuel", key=f"regen_visual_{lesson_id}"):
                    try:
                        with st.spinner("Génération du schéma visuel (JSON → SVG)..."):
                            vis_resp = api_post(
                                f"/organizations/{organization_id}/courses/{course_id}"
                                f"/modules/{module_id}/lessons/{lesson_id}/generate-visual",
                                params={"regenerate": "true"},
                                timeout=120,
                            )
                        if vis_resp.status_code == 200:
                            st.success("Schéma visuel mis à jour.")
                            st.rerun()
                        else:
                            show_api_error(vis_resp, "Génération du schéma impossible")
                    except requests.RequestException as exc:
                        st.error(f"Erreur de connexion : {exc}")
    elif is_admin:
        if st.button("Générer un schéma visuel (SVG)", key=f"gen_visual_{lesson_id}", type="primary"):
            try:
                with st.spinner("Génération du schéma visuel (JSON → SVG)..."):
                    vis_resp = api_post(
                        f"/organizations/{organization_id}/courses/{course_id}"
                        f"/modules/{module_id}/lessons/{lesson_id}/generate-visual",
                        timeout=120,
                    )
                if vis_resp.status_code == 200:
                    st.success("Schéma visuel généré.")
                    st.rerun()
                else:
                    show_api_error(vis_resp, "Génération du schéma impossible")
            except requests.RequestException as exc:
                st.error(f"Erreur de connexion : {exc}")


def render_generate_missing_visuals_button(
    *,
    organization_id: str,
    course_id: str,
    api_post,
    show_api_error,
):
    with st.expander("Schémas visuels des leçons"):
        st.caption("Génère automatiquement un schéma visuel (SVG) pour chaque leçon qui n'en possède pas encore.")
        if st.button("Générer les schémas manquants", type="primary", key=f"gen_missing_visuals_{course_id}"):
            try:
                with st.spinner("Génération des schémas visuels en cours..."):
                    resp = api_post(
                        f"/organizations/{organization_id}/courses/{course_id}/visuals/generate-missing",
                        timeout=600,
                    )
                if resp.status_code == 200:
                    data = resp.json()
                    st.success(
                        f"Terminé : {data.get('created_count', 0)} schéma(s) créé(s), "
                        f"{data.get('existing_count', 0)} déjà existant(s), "
                        f"{data.get('failed_count', 0)} échec(s)."
                    )
                else:
                    show_api_error(resp, "Génération des schémas impossible")
            except requests.RequestException as exc:
                st.error(f"Erreur de connexion : {exc}")


def render_generate_course_page(
    *,
    organization_id: str,
    organization_name: str,
    api_get,
    api_post,
    api_post_file,
    show_api_error,
    render_header,
    esc,
    open_generated_course,
):
    render_header(
        "Générer une formation",
        "Créez un plan structuré (4 modules, 12 leçons), rédigez les leçons et générez les quiz automatiquement.",
        meta=organization_name,
    )

    rag_docs = []
    try:
        docs_resp = api_get(f"/organizations/{organization_id}/documents/")
        if docs_resp.status_code == 200:
            rag_docs = docs_resp.json()
    except requests.RequestException:
        rag_docs = []

    mode_tab_rag, mode_tab_topic = st.tabs([
        "À partir d'un document (RAG)",
        "À partir d'un sujet libre",
    ])

    with mode_tab_rag:
        st.markdown(
            '<p class="note-line">Importez un fichier <strong>PDF, Word (.docx) ou Texte (.txt)</strong> '
            'ou choisissez un document déjà indexé. L\'IA générera le plan, les 12 leçons et les quiz '
            'directement à partir du contenu de votre document.</p>',
            unsafe_allow_html=True,
        )

        doc_source_mode = st.radio(
            "Source du document",
            options=["Importer un nouveau fichier", "Choisir un document existant"],
            horizontal=True,
            key="rag_doc_source_mode",
        )

        uploaded_doc_file = None
        selected_existing_doc_id = None

        if doc_source_mode == "Importer un nouveau fichier":
            uploaded_doc_file = st.file_uploader(
                "Fichier source (PDF, DOCX, TXT — max 20 Mo)",
                type=["pdf", "docx", "txt"],
                key="rag_course_uploader",
            )
        else:
            if not rag_docs:
                st.info("Aucun document importé pour le moment. Importez un fichier ci-dessus ou dans le menu Documents (RAG).")
            else:
                doc_map = {
                    d["id"]: f"{d['filename']} ({d['file_type'].upper()} · {d['chunk_count']} extraits)"
                    for d in rag_docs
                }
                doc_ids = list(doc_map.keys())
                preselected = st.session_state.get("rag_preselected_doc_id")
                default_index = doc_ids.index(preselected) if preselected in doc_ids else 0
                selected_existing_doc_id = st.selectbox(
                    "Document indexé",
                    options=doc_ids,
                    index=default_index,
                    format_func=lambda did: doc_map[did],
                    key="rag_selected_doc_id",
                )

        with st.form("rag_course_generation_form"):
            rc_left, rc_right = st.columns([2.2, 1])
            with rc_left:
                rag_topic = st.text_input(
                    "Titre / Sujet de la formation",
                    placeholder="Ex. : Procédures de sécurité interne (laisser vide pour déduire du fichier)",
                    key="rag_topic_input",
                )
            with rc_right:
                rag_level = st.selectbox(
                    "Niveau",
                    ["Débutant", "Intermédiaire", "Avancé"],
                    key="rag_level_select",
                )
            rag_objectives = st.text_area(
                "Objectifs pédagogiques",
                placeholder="Ex. : Maîtriser les règles, procédures et bonnes pratiques décrites dans le document...",
                height=110,
                key="rag_objectives_input",
            )
            opt_col1, opt_col2 = st.columns([1.4, 1])
            with opt_col1:
                rag_gen_quizzes = st.checkbox(
                    "Générer automatiquement les quiz pour les 12 leçons",
                    value=True,
                    key="rag_gen_quizzes",
                )
                rag_gen_visuals = st.checkbox(
                    "Générer un schéma visuel (SVG) par leçon",
                    value=True,
                    key="rag_gen_visuals",
                )
            with opt_col2:
                rag_questions_count = st.number_input(
                    "Questions par quiz",
                    min_value=1,
                    max_value=15,
                    value=5,
                    step=1,
                    key="rag_questions_count",
                )
            rag_submitted = st.form_submit_button("Lancer la génération complète (RAG)", type="primary")

        if rag_submitted:
            target_doc_id = selected_existing_doc_id
            target_filename = ""

            if doc_source_mode == "Importer un nouveau fichier":
                if not uploaded_doc_file:
                    st.warning("Veuillez importer un fichier PDF, DOCX ou TXT.")
                    target_doc_id = None
                else:
                    target_filename = uploaded_doc_file.name
                    try:
                        with st.spinner(f"Indexation RAG de « {target_filename} »..."):
                            up_resp = api_post_file(
                                f"/organizations/{organization_id}/documents/upload",
                                uploaded_doc_file,
                                timeout=180,
                            )
                        if up_resp.status_code == 201:
                            doc_info = up_resp.json()
                            target_doc_id = doc_info["id"]
                            st.info(
                                f"Document indexé : {doc_info['filename']} "
                                f"({doc_info['chunk_count']} extraits, {doc_info['char_count']} caractères)."
                            )
                        else:
                            show_api_error(up_resp, "Échec de l'importation du document")
                            target_doc_id = None
                    except requests.RequestException as exc:
                        st.error(f"Erreur de connexion lors de l'import : {exc}")
                        target_doc_id = None
            else:
                matched = next((d for d in rag_docs if d["id"] == target_doc_id), None)
                if matched:
                    target_filename = matched["filename"]

            if target_doc_id:
                final_topic = rag_topic.strip()
                if len(final_topic) < 3:
                    stem = target_filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " ").strip()
                    final_topic = f"Formation basée sur : {stem}" if stem else "Formation basée sur document"
                final_objectives = rag_objectives.strip()
                if len(final_objectives) < 10:
                    final_objectives = (
                        f"Acquérir et maîtriser les connaissances clés, concepts et pratiques "
                        f"présentés dans le document {target_filename or 'source'}."
                    )

                payload = {
                    "topic": final_topic[:200],
                    "level": rag_level,
                    "objectives": final_objectives[:2000],
                    "source_document_id": target_doc_id,
                    "generate_quizzes": bool(rag_gen_quizzes),
                    "questions_per_quiz": int(rag_questions_count),
                    "generate_visuals": bool(rag_gen_visuals),
                }
                try:
                    with st.spinner("Génération de la formation complète (plan, 12 leçons et quiz) à partir du document..."):
                        response = api_post(
                            f"/organizations/{organization_id}/courses/generate",
                            payload=payload,
                            timeout=900,
                        )
                    if response.status_code == 201:
                        st.session_state.generated_course = response.json()
                        st.success("Formation RAG générée avec succès !")
                    else:
                        show_api_error(response, "La génération RAG a échoué")
                except requests.Timeout:
                    st.error("Délai dépassé. Vérifiez le backend avant de relancer.")
                except requests.RequestException as exc:
                    st.error(f"Erreur de connexion : {exc}")

    with mode_tab_topic:
        st.markdown(
            '<p class="note-line">Précisez le sujet, le niveau visé et les objectifs pédagogiques. '
            'La génération complète peut prendre quelques minutes selon la longueur du programme.</p>',
            unsafe_allow_html=True,
        )

        with st.form("course_generation_form"):
            c_left, c_right = st.columns([2.2, 1])
            with c_left:
                topic = st.text_input(
                    "Sujet de la formation",
                    placeholder="Ex. : Maîtriser Python pour la Data Science",
                )
            with c_right:
                level = st.selectbox("Niveau", ["Débutant", "Intermédiaire", "Avancé"])
            objectives = st.text_area(
                "Objectifs pédagogiques",
                placeholder="Décrivez les compétences attendues à la fin de la formation...",
                height=130,
            )
            t_opt1, t_opt2 = st.columns([1.4, 1])
            with t_opt1:
                topic_gen_quizzes = st.checkbox(
                    "Générer automatiquement les quiz pour les 12 leçons",
                    value=False,
                    key="topic_gen_quizzes",
                )
                topic_gen_visuals = st.checkbox(
                    "Générer un schéma visuel (SVG) par leçon",
                    value=True,
                    key="topic_gen_visuals",
                )
            with t_opt2:
                topic_questions_count = st.number_input(
                    "Questions par quiz",
                    min_value=1,
                    max_value=15,
                    value=5,
                    step=1,
                    key="topic_questions_count",
                )
            submitted = st.form_submit_button("Lancer la génération", type="primary")

        if submitted:
            if len(topic.strip()) < 3:
                st.warning("Saisissez un sujet valide.")
            elif len(objectives.strip()) < 10:
                st.warning("Précisez les objectifs pédagogiques.")
            else:
                payload = {
                    "topic": topic.strip(),
                    "level": level,
                    "objectives": objectives.strip(),
                    "generate_quizzes": bool(topic_gen_quizzes),
                    "questions_per_quiz": int(topic_questions_count),
                    "generate_visuals": bool(topic_gen_visuals),
                }
                try:
                    with st.spinner("Génération en cours..."):
                        response = api_post(
                            f"/organizations/{organization_id}/courses/generate",
                            payload=payload,
                            timeout=900,
                        )
                    if response.status_code == 201:
                        st.session_state.generated_course = response.json()
                        st.success("Formation générée avec succès.")
                    else:
                        show_api_error(response, "La génération a échoué")
                except requests.Timeout:
                    st.error("Délai dépassé. Vérifiez le backend avant de relancer.")
                except requests.RequestException as exc:
                    st.error(f"Erreur de connexion : {exc}")

    if st.session_state.generated_course:
        result = st.session_state.generated_course
        st.write("")
        with st.container(border=True):
            rag_badge = (
                f' <span class="tag tag-accent">RAG · {esc(result.get("source_document_name"))}</span>'
                if result.get("source_document_name")
                else ""
            )
            st.markdown(
                f'<div class="item-meta"><span class="tag tag-ok">Dernière génération</span>{rag_badge}</div>'
                f'<div class="item-title" style="font-size:1.15rem;">{esc(result.get("title", "Formation"))}</div>',
                unsafe_allow_html=True,
            )
            w_col, x, y, z = st.columns(4)
            w_col.metric("Modules créés", result.get("modules_count", 0))
            x.metric("Leçons créées", result.get("lessons_count", 0))
            y.metric("Schémas SVG", result.get("visuals_count", 0))
            z.metric("Quiz créés", result.get("quizzes_count", 0))
            if result.get("quizzes_failed_count", 0) > 0:
                st.warning(
                    f"{result['quizzes_failed_count']} quiz n'ont pas pu être générés automatiquement. "
                    "Vous pouvez les relancer depuis la page Quiz."
                )
            if result.get("course_id"):
                st.button(
                    "Consulter la formation →",
                    type="primary",
                    on_click=open_generated_course,
                    args=(result.get("course_id"), result.get("title")),
                )


def render_documents_rag_page(
    *,
    organization_id: str,
    organization_name: str,
    api_get,
    api_post,
    api_post_file,
    api_delete,
    show_api_error,
    render_header,
    esc,
    format_datetime,
    open_generate_from_doc,
):
    render_header(
        "Base documentaire (RAG)",
        "Importez vos fichiers PDF, Word (.docx) ou Texte (.txt) pour générer des formations, leçons et quiz fidèles à vos documents.",
        meta=organization_name,
    )

    with st.container(border=True):
        st.markdown('<div class="sec-title">Importer un document source</div>', unsafe_allow_html=True)
        col_u1, col_u2 = st.columns([3, 1])
        with col_u1:
            new_file = st.file_uploader(
                "Choisir un fichier PDF, DOCX ou TXT (max 20 Mo)",
                type=["pdf", "docx", "txt"],
                key="docs_page_uploader",
            )
        with col_u2:
            st.write("")
            st.write("")
            if st.button("Indexer le document", type="primary", use_container_width=True, disabled=new_file is None):
                try:
                    with st.spinner(f"Extraction et indexation de « {new_file.name} »..."):
                        up_resp = api_post_file(
                            f"/organizations/{organization_id}/documents/upload",
                            new_file,
                            timeout=180,
                        )
                    if up_resp.status_code == 201:
                        doc_info = up_resp.json()
                        st.success(
                            f"« {doc_info['filename']} » indexé avec succès "
                            f"({doc_info['chunk_count']} extraits)."
                        )
                        st.rerun()
                    else:
                        show_api_error(up_resp, "Importation impossible")
                except requests.RequestException as exc:
                    st.error(f"Erreur de connexion : {exc}")

    st.write("")
    st.markdown('<div class="sec-title">Documents indexés</div>', unsafe_allow_html=True)

    try:
        docs_resp = api_get(f"/organizations/{organization_id}/documents/")
        if docs_resp.status_code != 200:
            show_api_error(docs_resp, "Impossible de charger les documents")
            docs_list = []
        else:
            docs_list = docs_resp.json()
    except requests.RequestException as exc:
        st.error(f"Erreur de connexion : {exc}")
        docs_list = []

    if not docs_list:
        st.info("Aucun document dans votre base RAG pour le moment.")
        return

    for doc in docs_list:
        size_kb = max(1, round((doc.get("file_size") or 0) / 1024))
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 1.3, 0.8])
            with c1:
                st.markdown(
                    f'<div class="item-meta">'
                    f'<span class="tag tag-accent">{esc(doc.get("file_type", "").upper())}</span>'
                    f'<span class="tag">{doc.get("chunk_count", 0)} extraits</span>'
                    f'<span class="tag">{size_kb} Ko</span>'
                    f'</div>'
                    f'<div class="item-title">{esc(doc.get("filename", "Document"))}</div>'
                    f'<div class="item-desc">Importé le {esc(format_datetime(doc.get("created_at")))} · '
                    f'{doc.get("char_count", 0):,} caractères</div>',
                    unsafe_allow_html=True,
                )
            with c2:
                st.write("")
                st.button(
                    "Générer un cours →",
                    key=f"gen_from_doc_{doc['id']}",
                    use_container_width=True,
                    on_click=open_generate_from_doc,
                    args=(doc["id"],),
                )
            with c3:
                st.write("")
                if st.button("Supprimer", key=f"del_doc_{doc['id']}", use_container_width=True):
                    try:
                        del_resp = api_delete(f"/organizations/{organization_id}/documents/{doc['id']}")
                        if del_resp.status_code == 200:
                            st.success("Document supprimé.")
                            st.rerun()
                        else:
                            show_api_error(del_resp, "Suppression impossible")
                    except requests.RequestException as exc:
                        st.error(f"Erreur de connexion : {exc}")

    st.divider()
    st.markdown('<div class="sec-title">Tester le RAG (Poser une question à un document)</div>', unsafe_allow_html=True)
    doc_options = {d["id"]: d["filename"] for d in docs_list}
    ask_doc_id = st.selectbox(
        "Document à interroger",
        options=list(doc_options.keys()),
        format_func=lambda did: doc_options[did],
        key="rag_ask_doc_id",
    )
    with st.form("rag_ask_form"):
        question = st.text_input(
            "Votre question",
            placeholder="Ex. : Quelles sont les règles principales décrites dans ce document ?",
        )
        ask_submitted = st.form_submit_button("Rechercher et répondre", type="primary")

    if ask_submitted:
        if len(question.strip()) < 3:
            st.warning("Saisissez une question valide.")
        else:
            try:
                with st.spinner("Recherche RAG et génération de la réponse..."):
                    ask_resp = api_post(
                        f"/organizations/{organization_id}/documents/{ask_doc_id}/ask",
                        payload={"question": question.strip(), "top_k": 5},
                        timeout=120,
                    )
                if ask_resp.status_code == 200:
                    ask_data = ask_resp.json()
                    with st.container(border=True):
                        st.markdown("#### Réponse RAG")
                        st.markdown(ask_data.get("answer", ""))
                        sources = ask_data.get("sources") or []
                        if sources:
                            with st.expander(f"Extraits sources utilisés ({len(sources)})"):
                                for src in sources:
                                    st.markdown(
                                        f"**Extrait #{src['chunk_index'] + 1}** · score `{src['score']}`"
                                    )
                                    st.caption(src.get("excerpt", ""))
                else:
                    show_api_error(ask_resp, "Impossible d'interroger le document")
            except requests.RequestException as exc:
                st.error(f"Erreur de connexion : {exc}")


def render_generate_missing_visuals_button(
    *,
    organization_id: str,
    course_id: str,
    api_post,
    show_api_error,
):
    with st.expander("Schémas visuels des leçons"):
        st.caption("Génère automatiquement un schéma visuel (SVG) pour chaque leçon qui n'en possède pas encore.")
        if st.button("Générer les schémas manquants", type="primary", key=f"gen_missing_visuals_{course_id}"):
            try:
                with st.spinner("Génération des schémas visuels en cours..."):
                    resp = api_post(
                        f"/organizations/{organization_id}/courses/{course_id}/visuals/generate-missing",
                        timeout=600,
                    )
                if resp.status_code == 200:
                    data = resp.json()
                    st.success(
                        f"Terminé : {data.get('created_count', 0)} schéma(s) créé(s), "
                        f"{data.get('existing_count', 0)} déjà existant(s), "
                        f"{data.get('failed_count', 0)} échec(s)."
                    )
                else:
                    show_api_error(resp, "Génération des schémas impossible")
            except requests.RequestException as exc:
                st.error(f"Erreur de connexion : {exc}")
