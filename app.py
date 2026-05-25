import streamlit as st
import random
import json
import os

# ==========================================
# 1. JSON 데이터베이스 I/O 함수
# ==========================================
DB_FILE = "user_data.json"
ROOM_FILE = "game_room.json"

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def load_game_room():
    if os.path.exists(ROOM_FILE):
        with open(ROOM_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"status": "대기", "game": "로비", "dealer_id": "", "player_id": ""}

def save_game_room(data):
    with open(ROOM_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


# ==========================================
# 2. 시스템 초기화 및 세션 상태 관리
# ==========================================
st.set_page_config(page_title="온라인 전략 도박 판넬", layout="centered")

if "my_id" not in st.session_state:
    st.session_state["my_id"] = ""
if "role" not in st.session_state:
    st.session_state["role"] = ""

db = load_db()
room = load_game_room()

name_to_id = {}
for uid, info in db.items():
    user_name = info.get("name", uid) 
    name_to_id[user_name] = uid

user_name_list = list(name_to_id.keys())


# ==========================================
# 3. 닉네임 선택 로그인 화면
# ==========================================
if not st.session_state["my_id"]:
    st.title("멀티 디바이스 전략 도박 시스템")
    st.subheader("등록된 본인의 닉네임을 선택하여 테이블에 앉으세요.")
    
    if not user_name_list:
        st.error("user_data.json 파일에 등록된 유저가 없거나 파일이 올바르지 않습니다.")
        st.stop()
        
    selected_name = st.selectbox("당신의 닉네임(이름)을 선택하세요:", user_name_list)
    role_input = st.radio("당신의 역할은 무엇입니까?", ["딜러(호스트)", "플레이어(도전자)"])
    
    if st.button("테이블 접속"):
        target_id = name_to_id[selected_name]
        
        st.session_state["my_id"] = target_id
        st.session_state["role"] = role_input
        
        if role_input == "딜러(호스트)":
            room["dealer_id"] = target_id
        else:
            room["player_id"] = target_id
        save_game_room(room)
        
        st.success(f"[{selected_name}]님 접속 성공! 보유 포인트: {db[target_id]['points']} P")
        st.rerun()
    st.stop()


# ==========================================
# 4. 사이드바 (실시간 유저 및 포인트 동기화)
# ==========================================
my_id = st.session_state["my_id"]
my_role = st.session_state["role"]
my_name = db[my_id].get("name", my_id)

st.sidebar.title("실시간 룸 상태")
st.sidebar.write(f"내 이름: {my_name}")
st.sidebar.write(f"내 역할: {my_role}")
st.sidebar.metric(label="내 보유 포인트", value=f"{db[my_id]['points']} P")
st.sidebar.markdown("---")

opp_role = "player_id" if my_role == "딜러(호스트)" else "dealer_id"
opp_id = room.get(opp_role, "")

if opp_id and opp_id in db:
    opp_name = db[opp_id].get("name", opp_id)
    st.sidebar.write(f"상대방: {opp_name}")
    st.sidebar.write(f"상대방 포인트: {db[opp_id]['points']} P")
else:
    st.sidebar.warning("상대방 접속 대기 중...")

if my_role == "딜러(호스트)":
    menu = st.sidebar.selectbox("게임 제어", ["로비", "Game 1: 스플릿 넘버", "Game 2: 넘버 펜스"])
    if room["game"] != menu:
        room["game"] = menu
        save_game_room(room)
else:
    st.sidebar.info(f"현재 진행 게임: {room['game']}")
    if st.sidebar.button("전황 새로고침"):
        st.rerun()


# ==========================================
# 5. 메인 게임 엔진
# ==========================================

# [로비 화면]
if room["game"] == "로비":
    st.title("온라인 도박 마스터룸")
    st.write(f"{my_name}님, 환영합니다. 상대방 기기와 실시간으로 동기화됩니다.")
    if my_role == "딜러(호스트)":
        st.info("왼쪽 사이드바에서 게임을 변경하면 플레이어의 화면도 같이 이동합니다.")
    else:
        st.warning("딜러가 게임을 시작할 때까지 대기해주세요. 시작되면 새로고침을 누르세요.")

# ------------------------------------------
# [GAME 1: 스플릿 넘버]
# ------------------------------------------
elif room["game"] == "Game 1: 스플릿 넘버":
    st.title("Game 1: 스플릿 넘버")
    
    if my_role == "딜러(호스트)":
        if st.button("카드 새로 셔플 및 분배"):
            deck = [i for i in range(1, 11)] * 2
            random.shuffle(deck)
            room["sn_d_hand"] = [deck.pop() for _ in range(5)]
            room["sn_p_hand"] = [deck.pop() for _ in range(5)]
            room["status"] = "선택중"
            room.pop("sn_d_atk", None)
            room.pop("sn_p_atk", None)
            save_game_room(room)
            st.rerun()

    if "sn_d_hand" in room and "sn_p_hand" in room:
        st.markdown("---")
        
        if my_role == "딜러(호스트)":
            st.subheader(f"딜러({my_name})의 차례")
            st.write(f"당신의 카드: {room['sn_d_hand']}")
            d_atk = st.multiselect("내 공격 카드 2장 고르기:", room['sn_d_hand'])
            if st.button("딜러 패 결정"):
                if len(d_atk) == 2:
                    room["sn_d_atk"] = d_atk
                    save_game_room(room)
                    st.success("딜러 선택 완료! 플레이어의 선택을 기다리세요.")
                else: st.error("정확히 2장 고르세요.")
                
        elif my_role == "플레이어(도전자)":
            st.subheader(f"플레이어({my_name})의 차례")
            st.write(f"당신의 카드: {room['sn_p_hand']}")
            p_atk = st.multiselect("내 공격 카드 2장 고르기:", room['sn_p_hand'])
            if st.button("플레이어 패 결정"):
                if len(p_atk) == 2:
                    room["sn_p_atk"] = p_atk
                    save_game_room(room)
                    st.success("플레이어 선택 완료! 딜러의 오픈 연산을 기다리세요.")
                else: st.error("정확히 2장 고르세요.")

        st.markdown("---")
        if "sn_d_atk" in room and "sn_p_atk" in room:
            st.success("두 사람 모두 패 분할을 마쳤습니다.")
            point_bet = st.number_input("승부 포인트 금액:", min_value=10, max_value=500, value=50, step=10)
            
            if st.button("최종 오픈 및 포인트 정산"):
                d_hand, p_hand = room["sn_d_hand"], room["sn_p_hand"]
                d_atk, p_atk = room["sn_d_atk"], room["sn_p_atk"]
                
                d_def = d_hand.copy()
                for c in d_atk: d_def.remove(c)
                p_def = p_hand.copy()
                for c in p_atk: p_def.remove(c)
                
                d_atk_sum, d_def_sum = sum(d_atk), sum(d_def)
                p_atk_sum, p_def_sum = sum(p_atk), sum(p_def)
                
                p_real_name = db[room["player_id"]]["name"]
                d_real_name = db[room["dealer_id"]]["name"]
                
                st.write(f"**{d_real_name} (딜러) 점수** -> 공격: {d_atk_sum}점 | 수비: {d_def_sum}점")
                st.write(f"**{p_real_name} (플레이어) 점수** -> 공격: {p_atk_sum}점 | 수비: {p_def_sum}점")
                
                p_win = False
                if (p_atk_sum > d_atk_sum and p_def_sum > d_def_sum) or \
                   (p_atk_sum >= d_atk_sum and p_def_sum > d_def_sum) or \
                   (p_atk_sum > d_atk_sum and p_def_sum == d_def_sum):
                    p_win = True
                
                p_uid = room["player_id"]
                d_uid = room["dealer_id"]
                
                if p_win:
                    st.success(f"{p_real_name} 승리! (+{point_bet} P)")
                    db[p_uid]["points"] += point_bet
                    db[d_uid]["points"] -= point_bet
                elif p_atk_sum == d_atk_sum and p_def_sum == d_def_sum:
                    st.warning("무승부입니다! 포인트 변동 없음.")
                else:
                    st.error(f"{d_real_name} 승리! (-{point_bet} P)")
                    db[p_uid]["points"] -= point_bet
                    db[d_uid]["points"] += point_bet
                
                save_db(db)
                room.pop("sn_d_hand", None)
                room.pop("sn_p_hand", None)
                save_game_room(room)
        else:
            st.info("상대방이 패를 고르는 중입니다. 고른 뒤 대기하거나 화면을 새로고침 하세요.")

# ------------------------------------------
# [GAME 2: 넘버 펜스]
# ------------------------------------------
elif room["game"] == "Game 2: 넘버 펜스":
    st.title("Game 2: 넘버 펜스")
    st.caption("각 영역 토큰의 가치 합은 무조건 15여야 세팅이 저장됩니다.")
    
    if my_role == "딜러(호스트)":
        st.subheader(f"딜러({my_name}) 토큰 배치")
        d_cols = st.columns(5)
        d = [0]*5
        for i in range(5):
            with d_cols[i]: d[i] = st.number_input(f"땅 {i+1}", 0, 15, 3, key=f"net_d_{i}")
        if st.button("딜러 배치 확정"):
            if sum(d) == 15:
                room["nf_d_board"] = d
                save_game_room(room)
                st.success("딜러 진형 배치 완료!")
            else: st.error("합이 15가 아닙니다.")
            
    elif my_role == "플레이어(도전자)":
        st.subheader(f"플레이어({my_name}) 토큰 배치")
        p_cols = st.columns(5)
        p = [0]*5
        for i in range(5):
            with p_cols[i]: p[i] = st.number_input(f"땅 {i+1}", 0, 15, 3, key=f"net_p_{i}")
        if st.button("플레이어 배치 확정"):
            if sum(p) == 15:
                room["nf_p_board"] = p
                save_game_room(room)
                st.success("플레이어 진형 배치 완료!")
            else: st.error("합이 15가 아닙니다.")
            
    st.markdown("---")
    if "nf_d_board" in room and "nf_p_board" in room:
        st.success("양 진형 배치가 완료되었습니다!")
        point_bet = st.number_input("영토 승부 포인트 금액:", min_value=10, max_value=500, value=50, key="nf_bet")
        
        if st.button("영토 오픈 및 포인트 정산"):
            d_board = room["nf_d_board"]
            p_board = room["nf_p_board"]
            d_wins, p_wins = 0, 0
            
            p_real_name = db[room["player_id"]]["name"]
            d_real_name = db[room["dealer_id"]]["name"]
            
            for i in range(5):
                st.write(f"**[{i+1}번 영토]** {d_real_name}: {d_board[i]} VS {p_real_name}: {p_board[i]}")
                if d_board[i] > p_board[i]: d_wins += 1
                elif d_board[i] < p_board[i]: p_wins += 1
            
            st.markdown(f"**최종 깃발 스코어** -> 딜러: {d_wins} | 플레이어: {p_wins}")
            
            p_uid = room["player_id"]
            d_uid = room["dealer_id"]
            
            if p_wins > d_wins:
                st.success(f"과반 점령으로 {p_real_name} 대승! (+{point_bet} P)")
                db[p_uid]["points"] += point_bet
                db[d_uid]["points"] -= point_bet
            elif d_wins > p_wins:
                st.error(f"영토 수호 성공으로 {d_real_name} 대승! (+{point_bet} P)")
                db[p_uid]["points"] -= point_bet
                db[d_uid]["points"] += point_bet
            else:
                st.warning("무승부입니다.")
                
            save_db(db)
            room.pop("nf_d_board", None)
            room.pop("nf_p_board", None)
            save_game_room(room)
    else:
        st.info("상대방이 진형을 배치하고 있습니다. 완료될 때까지 대기해 주세요.")