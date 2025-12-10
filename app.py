###########################################
# SISTEMA COMPLETO STREAMLIT
# LOGIN + CADASTRO + RECUPERAÇÃO DE SENHA
# DASHBOARD ADMIN + PACIENTE
# BANCO COMPLETO COM HISTÓRICO POR PACIENTE
###########################################

import streamlit as st
import sqlite3
import hashlib
import pandas as pd
from math import ceil
from datetime import datetime, date, time
import base64

###########################################
# CONFIG STREAMLIT
###########################################
st.set_page_config(
    page_title="Sistema de Tratamento",
    page_icon="💊",
    layout="wide"
)

###########################################
# FUNÇÃO PARA BACKGROUND SOMENTE NA TELA DE LOGIN
###########################################
def set_login_background(image_file: str):

    with open(image_file, "rb") as f:
        data = base64.b64encode(f.read()).decode()

    css = f"""
    <style>

    /* Remove padding do conteúdo principal */
    .block-container {{
        padding: 0 !important;
        margin: 0 !important;
        background: transparent !important;
    }}

    /* Aplica o fundo apenas na área principal (não sidebar) */
    .stApp > header {{
        display: none !important;
    }}

    [data-testid="stAppViewContainer"] {{
        background-image: url("data:image/jpg;base64,{data}");
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        padding: 0 !important;
        margin: 0 !important;
    }}

    /* Sidebar continua branca */
    [data-testid="stSidebar"] {{
        background-color: white !important;
    }}

    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


###########################################
# BANCO DE DADOS
###########################################
DB_NAME = "pacientes.db"

def get_conn():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            whatsapp TEXT,
            aniversario TEXT,
            username TEXT UNIQUE,
            senha_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','paciente')),
            ativo INTEGER NOT NULL DEFAULT 1
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS historico_sintomas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente_id INTEGER,
            data TEXT,
            dor INTEGER,
            nausea INTEGER,
            ansiedade INTEGER,
            depressao INTEGER,
            insonia INTEGER,
            crise INTEGER,
            outros TEXT,
            FOREIGN KEY(paciente_id) REFERENCES usuarios(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS historico_efeitos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente_id INTEGER,
            data TEXT,
            efeito TEXT,
            intensidade INTEGER,
            dose REAL,
            obs TEXT,
            FOREIGN KEY(paciente_id) REFERENCES usuarios(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS historico_progresso (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente_id INTEGER,
            data TEXT,
            horario TEXT,
            dose REAL,
            obs TEXT,
            FOREIGN KEY(paciente_id) REFERENCES usuarios(id)
        )
    """)

    conn.commit()
    conn.close()

def hash_pwd(pwd: str) -> str:
    return hashlib.sha256(pwd.encode()).hexdigest()

def criar_admin_padrao():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM usuarios WHERE role='admin'")
    admin = cur.fetchone()

    if not admin:
        cur.execute("""
            INSERT INTO usuarios(nome, whatsapp, aniversario, username, senha_hash, role, ativo)
            VALUES (?, ?, ?, ?, ?, 'admin', 1)
        """, ("Administrador", "", "", "admin", hash_pwd("admin123")))
        conn.commit()

    conn.close()

# CONTROLE DE TELAS DE LOGIN
if "tela_login" not in st.session_state:
    st.session_state.tela_login = "login"

###########################################
# LOGIN + CADASTRO + RECUPERAÇÃO
###########################################
def login_page():

    st.markdown("## 🔐 Login")
    username = st.text_input("Usuário")
    senha = st.text_input("Senha", type="password")
    btn = st.button("Entrar")

    if btn:
        user = get_user(username)
        if not user:
            st.error("Usuário não encontrado.")
        else:
            if user["ativo"] == 0:
                st.error("Usuário desativado. Fale com o administrador.")
            elif hash_pwd(senha) == user["senha_hash"]:
                st.session_state.auth = True
                st.session_state.role = user["role"]
                st.session_state.user = user["username"]
                st.session_state.user_id = user["id"]
                st.rerun()
            else:
                st.error("Senha incorreta.")

    st.markdown("---")

    colA, colB = st.columns(2)
    if colA.button("🆕 Criar conta"):
        st.session_state.tela_login = "cadastro"
        st.rerun()
    if colB.button("❓ Esqueci minha senha"):
        st.session_state.tela_login = "recuperar"
        st.rerun()

    if st.session_state.tela_login == "cadastro":
        st.markdown("## 🆕 Criar Conta")
        nome = st.text_input("Nome completo")
        whatsapp = st.text_input("WhatsApp (com DDD)")
        username = st.text_input("Login")
        senha = st.text_input("Senha", type="password")
        senha2 = st.text_input("Confirmar senha", type="password")

        if st.button("Salvar cadastro"):
            if senha != senha2:
                st.error("As senhas não conferem!")
            elif not nome or not username or not senha:
                st.error("Preencha todos os campos obrigatórios!")
            else:
                cadastrar_paciente(nome, whatsapp, "", username, senha)
                st.success("Conta criada com sucesso! Faça login.")
                st.session_state.tela_login = "login"
                st.rerun()

        if st.button("⬅️ Voltar"):
            st.session_state.tela_login = "login"
            st.rerun()

    if st.session_state.tela_login == "recuperar":
        st.markdown("## 🔑 Recuperar Senha")
        user_rec = st.text_input("Digite seu login")

        if st.button("Resetar senha"):
            user = get_user(user_rec)
            if not user:
                st.error("Usuário não encontrado.")
            else:
                import random
                nova_senha = "med" + str(random.randint(1000, 9999))
                nova_hash = hash_pwd(nova_senha)

                conn = get_conn()
                conn.execute(
                    "UPDATE usuarios SET senha_hash=? WHERE id=?",
                    (nova_hash, user["id"])
                )
                conn.commit()
                conn.close()

                st.success(f"Sua nova senha é: **{nova_senha}**")

        if st.button("⬅️ Voltar"):
            st.session_state.tela_login = "login"
            st.rerun()

###########################################
# CRUD USUÁRIOS
###########################################
def cadastrar_paciente(nome, whatsapp, aniversario, username, senha):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO usuarios (nome, whatsapp, aniversario, username, senha_hash, role, ativo)
        VALUES (?, ?, ?, ?, ?, 'paciente', 1)
    """, (nome, whatsapp, aniversario, username, hash_pwd(senha)))
    conn.commit()
    conn.close()

def atualizar_paciente(paciente_id, nome, whatsapp, aniversario, username):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        UPDATE usuarios
        SET nome=?, whatsapp=?, aniversario=?, username=?
        WHERE id=?
    """, (nome, whatsapp, aniversario, username, paciente_id))
    conn.commit()
    conn.close()

def desativar_paciente(paciente_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE usuarios SET ativo=0 WHERE id=?", (paciente_id,))
    conn.commit()
    conn.close()

def get_user(username):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM usuarios WHERE username=?", (username,))
    user = cur.fetchone()
    conn.close()
    return user

def list_pacientes():
    conn = get_conn()
    df = pd.read_sql_query("""
        SELECT id, nome, whatsapp, aniversario, username
        FROM usuarios
        WHERE role='paciente' AND ativo=1
        ORDER BY id ASC
    """, conn)
    conn.close()
    return df

###########################################
# ALTERAR SENHA PÓS-LOGIN
###########################################
def alterar_senha():
    st.markdown("## 🔐 Alterar Senha")
    senha_atual = st.text_input("Senha atual", type="password")
    nova = st.text_input("Nova senha", type="password")
    nova2 = st.text_input("Confirmar nova senha", type="password")

    if st.button("Salvar nova senha"):
        user = get_user(st.session_state.user)
        if hash_pwd(senha_atual) != user["senha_hash"]:
            st.error("Senha atual incorreta.")
        elif nova != nova2:
            st.error("As senhas não conferem.")
        else:
            conn = get_conn()
            conn.execute(
                "UPDATE usuarios SET senha_hash=? WHERE id=?",
                (hash_pwd(nova), user["id"])
            )
            conn.commit()
            conn.close()
            st.success("Senha alterada com sucesso!")
            st.rerun()

###########################################
# DASHBOARD ADMIN
###########################################
def admin_dashboard():
    st.title("👨‍⚕️ Painel Administrativo")

    tab1, tab2, tab3 = st.tabs(["Cadastrar paciente", "Pacientes cadastrados", "Gráficos"])

    with tab1:
        nome = st.text_input("Nome completo", key="cad_nome")
        whatsapp = st.text_input("WhatsApp (com DDD)", key="cad_whats")
        aniversario = st.date_input(
            "Aniversário",
            value=date(1990, 1, 1),
            key="cad_aniv",
            format="DD/MM/YYYY"
        )
        username = st.text_input("Login", key="cad_user")
        senha = st.text_input("Senha", type="password", key="cad_senha")
        senha2 = st.text_input("Confirmar senha", type="password", key="cad_senha2")

        if st.button("Salvar paciente", key="cad_btn"):
            if senha != senha2:
                st.error("As senhas não conferem!")
            elif not nome or not username or not senha:
                st.error("Preencha todos os campos obrigatórios!")
            else:
                cadastrar_paciente(
                    nome,
                    whatsapp,
                    aniversario.isoformat(),
                    username,
                    senha
                )
                st.success("Paciente cadastrado com sucesso!")

    with tab2:
        df = list_pacientes()

        if df.empty:
            st.info("Nenhum paciente cadastrado.")
        else:
            for _, row in df.iterrows():
                col1, col2, col3, col4, col5, col6, col7 = st.columns([1, 3, 3, 3, 3, 2, 2])
                col1.write(int(row["id"]))
                col2.write(row["nome"])
                col3.write(row["whatsapp"] if row["whatsapp"] else "-")
                col4.write(row["aniversario"] if row["aniversario"] else "-")
                col5.write(row["username"])

                if col6.button("✏️ Editar", key=f"edit_{row['id']}"):
                    st.session_state["editar_usuario"] = int(row["id"])

                if col7.button("🧨 Desativar", key=f"delete_{row['id']}"):
                    desativar_paciente(int(row["id"]))
                    st.success("Paciente desativado (histórico mantido).")
                    st.rerun()

            if "editar_usuario" in st.session_state:
                paciente_id = st.session_state["editar_usuario"]
                conn = get_conn()
                paciente = conn.execute(
                    "SELECT * FROM usuarios WHERE id=?",
                    (paciente_id,)
                ).fetchone()
                conn.close()

                if paciente:
                    e_nome = st.text_input(
                        "Nome",
                        value=paciente["nome"],
                        key="edit_nome"
                    )
                    e_whatsapp = st.text_input(
                        "WhatsApp",
                        value=paciente["whatsapp"] or "",
                        key="edit_whats"
                    )
                    try:
                        dt_aniv = datetime.fromisoformat(
                            paciente["aniversario"]
                        ).date() if paciente["aniversario"] else date(1990, 1, 1)
                    except Exception:
                        dt_aniv = date(1990, 1, 1)

                    e_aniversario = st.date_input(
                        "Aniversário",
                        value=dt_aniv,
                        key="edit_aniv",
                        format="DD/MM/YYYY"
                    )
                    e_username = st.text_input(
                        "Login",
                        value=paciente["username"],
                        key="edit_user"
                    )

                    if st.button("Salvar alterações", key="btn_salvar_edit"):
                        atualizar_paciente(
                            paciente_id,
                            e_nome,
                            e_whatsapp,
                            e_aniv.isoformat(),
                            e_username
                        )
                        st.success("Paciente atualizado com sucesso!")
                        del st.session_state["editar_usuario"]
                        st.rerun()

                    if st.button("Cancelar edição", key="btn_cancel_edit"):
                        del st.session_state["editar_usuario"]
                        st.rerun()

    with tab3:
        df = list_pacientes()
        if df.empty:
            st.info("Nenhum paciente cadastrado.")
        else:
            df["aniversario_dt"] = pd.to_datetime(df["aniversario"], errors="coerce")
            df["mes"] = df["aniversario_dt"].dt.month
            st.bar_chart(df["mes"].value_counts().sort_index())

###########################################
# FUNÇÕES SALVAR HISTÓRICOS (PACIENTE)
###########################################
def save_sintoma(paciente_id, linha):
    conn = get_conn()
    conn.execute("""
        INSERT INTO historico_sintomas
        (paciente_id, data, dor, nausea, ansiedade, depressao, insonia, crise, outros)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        paciente_id,
        linha["Data"],
        linha["Dor"],
        linha["Nausea"],
        linha["Ansiedade"],
        linha["Depressao"],
        linha["Insonia"],
        linha["Crise"],
        linha["Outros"]
    ))
    conn.commit()
    conn.close()

def load_sintomas(paciente_id):
    conn = get_conn()
    df = pd.read_sql_query(f"""
        SELECT data AS Data, dor AS 'Dor (1-10)', nausea AS 'Náusea (1-10)',
               ansiedade AS 'Ansiedade (1-10)', depressao AS 'Depressão (1-10)',
               insonia AS 'Insônia (1-10)', crise AS 'Crise convulsiva (1-10)',
               outros AS 'Outros sintomas'
        FROM historico_sintomas WHERE paciente_id={paciente_id}
        ORDER BY id DESC
    """, conn)
    conn.close()
    return df

def save_efeito(paciente_id, linha):
    conn = get_conn()
    conn.execute("""
        INSERT INTO historico_efeitos
        (paciente_id, data, efeito, intensidade, dose, obs)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        paciente_id,
        linha["Data"],
        linha["Efeito colateral"],
        linha["Intensidade (1-10)"],
        linha["Dose (mg)"],
        linha["Observações"]
    ))
    conn.commit()
    conn.close()

def load_efeitos(paciente_id):
    conn = get_conn()
    df = pd.read_sql_query(f"""
        SELECT data AS Data, efeito AS 'Efeito colateral',
               intensidade AS 'Intensidade (1-10)', dose AS 'Dose (mg)',
               obs AS Observações
        FROM historico_efeitos WHERE paciente_id={paciente_id}
        ORDER BY id DESC
    """, conn)
    conn.close()
    return df

def save_progresso(paciente_id, linha):
    conn = get_conn()
    conn.execute("""
        INSERT INTO historico_progresso
        (paciente_id, data, horario, dose, obs)
        VALUES (?, ?, ?, ?, ?)
    """, (
        paciente_id,
        linha["Data"],
        linha["Horário"],
        linha["Dose (mg)"],
        linha["Observações"]
    ))
    conn.commit()
    conn.close()

def load_progresso(paciente_id):
    conn = get_conn()
    df = pd.read_sql_query(f"""
        SELECT data AS Data, horario AS Horário,
               dose AS 'Dose (mg)', obs AS Observações
        FROM historico_progresso WHERE paciente_id={paciente_id}
        ORDER BY id DESC
    """, conn)
    conn.close()
    return df

###########################################
# ÁREA DO PACIENTE
###########################################
def paciente_area():
    paciente_id = st.session_state.user_id
    st.title("💊 Painel de Acompanhamento do Tratamento")

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "Sintomas iniciais",
        "Efeitos colaterais",
        "Progressão da dose",
        "Calculadora de dose",
        "Calculadora de preço",
        "Duração do frasco"
    ])

    # 1 — Sintomas
    with tab1:
        with st.form("form_sintomas"):
            data = st.date_input(
                "Data",
                value=date.today(),
                key="sin_data",
                format="DD/MM/YYYY"
            )
            dor = st.slider("Dor (1-10)", 0, 10, 0, key="sin_dor")
            nausea = st.slider("Náusea (1-10)", 0, 10, 0, key="sin_nausea")
            ansiedade = st.slider("Ansiedade (1-10)", 0, 10, 0, key="sin_ans")
            depressao = st.slider("Depressão (1-10)", 0, 10, 0, key="sin_depr")
            insonia = st.slider("Insônia (1-10)", 0, 10, 0, key="sin_ins")
            crise = st.slider("Crise convulsiva (1-10)", 0, 10, 0, key="sin_crise")
            outros = st.text_input(
                "Outros sintomas (opcional)",
                "",
                key="sin_outros"
            )

            submitted = st.form_submit_button("Salvar sintomas", key="btn_sintomas")

            if submitted:
                linha = {
                    "Data": data.strftime("%d/%m/%Y"),
                    "Dor": dor,
                    "Nausea": nausea,
                    "Ansiedade": ansiedade,
                    "Depressao": depressao,
                    "Insonia": insonia,
                    "Crise": crise,
                    "Outros": outros,
                }
                save_sintoma(paciente_id, linha)
                st.success("Sintomas salvos com sucesso!")

        df_s = load_sintomas(paciente_id)
        if df_s.empty:
            st.info("Nenhum sintoma registrado ainda.")
        else:
            st.dataframe(df_s, use_container_width=True)

    # 2 — Efeitos
    with tab2:
        with st.form("form_efeitos"):
            data = st.date_input(
                "Data",
                value=date.today(),
                key="efe_data",
                format="DD/MM/YYYY"
            )
            efeito = st.text_input(
                "Efeito colateral observado",
                key="efe_txt"
            )
            intensidade = st.slider(
                "Intensidade (1-10)",
                0,
                10,
                0,
                key="efe_int"
            )
            dose_mg = st.number_input(
                "Dose (mg) no momento do efeito",
                min_value=0.0,
                key="efe_dose"
            )
            obs = st.text_area("Observações", "", key="efe_obs")

            submitted = st.form_submit_button(
                "Salvar efeito colateral",
                key="btn_efeitos"
            )

            if submitted:
                linha = {
                    "Data": data.strftime("%d/%m/%Y"),
                    "Efeito colateral": efeito,
                    "Intensidade (1-10)": intensidade,
                    "Dose (mg)": dose_mg,
                    "Observações": obs,
                }
                save_efeito(paciente_id, linha)
                st.success("Efeito colateral salvo com sucesso!")

        df_e = load_efeitos(paciente_id)
        if df_e.empty:
            st.info("Nenhum efeito colateral registrado ainda.")
        else:
            st.dataframe(df_e, use_container_width=True)

    # 3 — Progressão
    with tab3:
        with st.form("form_prog"):
            data = st.date_input(
                "Data",
                value=date.today(),
                key="prog_data",
                format="DD/MM/YYYY"
            )
            horario = st.time_input(
                "Horário",
                value=time(8, 0),
                key="prog_time"
            )
            dose_mg = st.number_input(
                "Dose (mg)",
                min_value=0.0,
                key="prog_dose"
            )
            obs = st.text_area("Observações", "", key="prog_obs")

            submitted = st.form_submit_button(
                "Salvar registro de dose",
                key="btn_prog"
            )

            if submitted:
                linha = {
                    "Data": data.strftime("%d/%m/%Y"),
                    "Horário": horario.strftime("%H:%M"),
                    "Dose (mg)": dose_mg,
                    "Observações": obs,
                }
                save_progresso(paciente_id, linha)
                st.success("Registro de dose salvo com sucesso!")

        df_p = load_progresso(paciente_id)
        if df_p.empty:
            st.info("Nenhum registro de dose ainda.")
        else:
            st.dataframe(df_p, use_container_width=True)

    # 4 — Calculadora de dose
    with tab4:
        col1, col2 = st.columns(2)
        with col1:
            mg_ml = st.number_input(
                "mg por ml (mg/ml)",
                min_value=0.0,
                step=0.1,
                key="calc_mg_ml"
            )
            gotas_ml = st.number_input(
                "gotas por ml (gotas/ml)",
                min_value=0.0,
                step=0.1,
                key="calc_gotas_ml"
            )
        with col2:
            gotas_dose = st.number_input(
                "gotas por dose (gotas)",
                min_value=0.0,
                step=0.5,
                key="calc_gotas_dose"
            )
            dose_desejada = st.number_input(
                "dose desejada (mg) (opcional)",
                min_value=0.0,
                step=0.1,
                key="calc_dose_desejada"
            )

        if st.button("Calcular dose", key="btn_calc_dose"):
            if mg_ml <= 0 or gotas_ml <= 0:
                st.error("Preencha valores válidos para mg/ml e gotas/ml.")
            else:
                mg_gota = mg_ml / gotas_ml
                mg_dose = mg_gota * gotas_dose
                st.subheader("Resultados do cálculo")
                st.write(f"mg por gota: {mg_gota:.4f} mg/gota")
                st.write(f"mg por dose (com {gotas_dose} gotas): {mg_dose:.4f} mg")

                if dose_desejada > 0:
                    gotas_necessarias = ceil(dose_desejada / mg_gota)
                    dose_real_mg = gotas_necessarias * mg_gota
                    st.write(
                        f"Gotas necessárias (~{dose_desejada} mg): "
                        f"{gotas_necessarias} gotas"
                    )
                    st.write(f"Dose real: {dose_real_mg:.4f} mg")

    # 5 — Calculadora de preço
    with tab5:
        col1, col2 = st.columns(2)
        with col1:
            qtd_mg = st.number_input(
                "Quantidade total de mg no frasco (mg)",
                min_value=0.0,
                step=1.0,
                key="preco_qtd_mg"
            )
            qtd_ml = st.number_input(
                "Quantidade total de ml do frasco (ml)",
                min_value=0.0,
                step=0.1,
                key="preco_qtd_ml"
            )
        with col2:
            preco = st.number_input(
                "Preço do frasco (R$)",
                min_value=0.0,
                step=0.5,
                key="preco_valor"
            )
            frete = st.number_input(
                "Frete / custos adicionais (R$)",
                min_value=0.0,
                step=0.5,
                key="preco_frete"
            )

        dose_mg = st.number_input(
            "Dose usada (mg) (para calcular custo por dose)",
            min_value=0.0,
            step=0.1,
            key="preco_dose"
        )

        if st.button("Calcular preço", key="btn_calc_preco"):
            preco_total = preco + frete
            if qtd_mg <= 0 or qtd_ml <= 0:
                st.error("Valores inválidos.")
            else:
                preco_por_mg = preco_total / qtd_mg
                preco_por_ml = preco_total / qtd_ml
                st.subheader("Resultados")
                st.write(f"Preço total (frasco+frete): R$ {preco_total:.2f}")
                st.write(f"Preço por mg: R$ {preco_por_mg:.6f}")
                st.write(f"Preço por ml: R$ {preco_por_ml:.4f}")
                if dose_mg > 0:
                    custo_por_dose = preco_por_mg * dose_mg
                    st.write(
                        f"Custo por dose ({dose_mg} mg): R$ {custo_por_dose:.4f}"
                    )

    # 6 — Duração do frasco
    with tab6:
        col1, col2 = st.columns(2)
        with col1:
            mg_por_ml_dur = st.number_input(
                "mg por ml (mg/ml)",
                min_value=0.0,
                step=0.1,
                key="dur_mg_ml"
            )
            qtd_ml_frasco_dur = st.number_input(
                "Quantidade total de ml do frasco (ml)",
                min_value=0.0,
                step=0.1,
                key="dur_qtd_ml"
            )
        with col2:
            dose_dia_mg = st.number_input(
                "Dose usada por dia (mg/dia)",
                min_value=0.0,
                step=0.1,
                key="dur_dose_dia"
            )

        if st.button("Calcular duração do frasco", key="btn_calc_dur"):
            if mg_por_ml_dur <= 0 or qtd_ml_frasco_dur <= 0 or dose_dia_mg <= 0:
                st.error("Todos os valores devem ser maiores que zero.")
            else:
                total_mg_frasco = mg_por_ml_dur * qtd_ml_frasco_dur
                dias_duracao = total_mg_frasco / dose_dia_mg
                frascos_30_dias = (
                    ceil(30 / dias_duracao) if dias_duracao > 0 else None
                )

                st.subheader("Resultados")
                st.write(f"Total de mg no frasco: {total_mg_frasco:.2f} mg")
                st.write(f"Duração estimada: {dias_duracao:.1f} dias")
                if frascos_30_dias is not None:
                    st.write(
                        f"Frascos necessários para 30 dias: {frascos_30_dias}"
                    )

###########################################
# MAIN
###########################################
def main():
    create_tables()
    criar_admin_padrao()

    if "auth" not in st.session_state:
        st.session_state.auth = False

    # BACKGROUND APENAS NA TELA DE LOGIN
    if not st.session_state.auth:
        set_login_background("images/banner_abc.jpg")

    # SIDEBAR
    with st.sidebar:
        st.markdown("### Sistema de Tratamento 💊")

        if st.session_state.auth:
            st.write(f"Usuário: **{st.session_state.user}**")

            if st.button("🔑 Trocar senha"):
                alterar_senha()
                return

            if st.button("Sair", key="logout"):
                st.session_state.auth = False
                st.session_state.role = None
                st.session_state.user = None
                st.session_state.user_id = None
                st.rerun()
        else:
            st.info("Faça login para acessar.")
            login_page()

    # ÁREA LOGADA
    if st.session_state.auth:
        if st.session_state.role == "admin":
            admin_dashboard()
        else:
            paciente_area()


if __name__ == "__main__":
    main()
