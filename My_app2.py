import datetime
import pandas as pd
import streamlit as st

# 1. ページの設定
st.set_page_config(page_title="フォークソング研究部部費管理システム", page_icon="💰", layout="wide")

st.title("💰 フォークソング研究部 部費管理システム")
st.markdown("---")

# 📌 1人あたりの一律の部費を設定
FEES_PER_PERSON = 5000

# 2. データの初期化（サークルの初期部員データ）
if "member_data" not in st.session_state:
    data = {
        "部員名": [
            "田中 太郎", "佐藤 次郎", "鈴木 花子", "高橋 健太", "渡辺 由美",
            "伊藤 翼", "山本 薫", "中村 蓮", "小林 葵", "加藤 結衣"
        ],
        "学年": ["4年", "3年", "3年", "2年", "2年", "2年", "1年", "1年", "1年", "1年"],
        "現在の支払額（円）": [5000, 0, 5000, 2000, 5000, 0, 5000, 0, 3000, 0],
        "残りの額（円）": [0, 5000, 0, 3000, 0, 5000, 0, 5000, 2000, 5000],
        "支払状態": [
            "完納", "未納", "完納", "一部未納", "完納", 
            "未納", "完納", "未納", "一部未納", "未納"
        ],
        "最終入金日": [
            "2026-04-10", "-", "2026-04-12", "2026-05-01", "2026-04-15",
            "-", "2026-05-10", "-", "2026-05-18", "-"
        ]
    }
    st.session_state.member_data = pd.DataFrame(data)

df = st.session_state.member_data

# 3. リアルタイムアラート（財務ダッシュボード）
st.subheader("📊 財務ダッシュボード")

total_collected = df["現在の支払額（円）"].sum()
total_unpaid = df["残りの額（円）"].sum()
total_expected = len(df) * FEES_PER_PERSON
achievement_rate = (total_collected / total_expected) * 100 if total_expected > 0 else 0

col1, col2, col3 = st.columns(3)
with col1:
    st.metric(label="現在の部費総残高 (集計額)", value=f"{total_collected:,} 円")
with col2:
    st.metric(label="未納部費の総額 (残り必要な額)", value=f"{total_unpaid:,} 円", delta=f"目標総額: {total_expected:,} 円", delta_color="inverse")
with col3:
    st.metric(label="部費集金 達成率", value=f"{achievement_rate:.1f} %")

st.markdown("---")

# 4. メインレイアウト（左側にコントロール、右側に一覧表）
col_left, col_right = st.columns([1, 2])

with col_right:
    st.subheader("📋 部員名簿と部費納入状況")
    st.dataframe(df, use_container_width=True, height=500)

with col_left:
    st.subheader("⚙️ 操作メニュー")
    
    # 💡 ユーザーの要望に合わせて3つのモードに拡張しました！
    operation_mode = st.radio(
        "行う操作を選択してください",
        options=["💰 部費の支払記録", "✏️ 部員情報の修正", "🆕 新入部員の登録"],
        horizontal=False
    )
    
    st.markdown("---")
    
    # ------------------ 【モード1：部費の支払記録】 ------------------
    if operation_mode == "💰 部費の支払記録":
        st.write("### 📝 支払データの更新")
        
        selected_name = st.selectbox(
            "部員を選択してください",
            options=df["部員名"].tolist()
        )
        
        selected_index = df[df["部員名"] == selected_name].index[0]
        selected_member = df.iloc[selected_index]
        
        st.info(f"現在の状況: **{selected_member['支払状態']}**\n- 支払済: {selected_member['現在の支払額（円）']:,}円\n- 残り額: {selected_member['残りの額（円）']:,}円")
        
        # すでに全額払っている場合はフォームを出さない
        if selected_member['残りの額（円）'] == 0:
            st.success("🎉 この部員はすでに部費を【完納】しています！")
        else:
            with st.form("pay_form", clear_on_submit=False):
                # 💡 入力しづらい数字ボックスをやめて、直感的な「スライダー方式」に変更！
                # 残っている金額（例：3,000円）が自動的にスライダーの最大値になります。
                max_payable = int(selected_member['残りの額（円）'])
                payment_amount = st.slider(
                    "今回受け取った金額 (円)", 
                    min_value=0, 
                    max_value=max_payable, 
                    step=500,
                    value=max_payable # デフォルトで「残り全額を払う」にセット
                )
                
                submit_button = st.form_submit_button("💾 支払いを記録する")
                
                if submit_button:
                    new_paid = selected_member["現在の支払額（円）"] + payment_amount
                    new_unpaid = FEES_PER_PERSON - new_paid
                    
                    if new_paid >= FEES_PER_PERSON:
                        new_status = "完納"
                    elif new_paid > 0:
                        new_status = "一部未納"
                    else:
                        new_status = "未納"
                    
                    today_str = datetime.date.today().strftime("%Y-%m-%d")
                    
                    st.session_state.member_data.at[selected_index, "現在の支払額（円）"] = new_paid
                    st.session_state.member_data.at[selected_index, "残りの額（円）"] = new_unpaid
                    st.session_state.member_data.at[selected_index, "支払状態"] = new_status
                    st.session_state.member_data.at[selected_index, "最終入金日"] = today_str
                    
                    st.success(f"🎉 {selected_name} さんから {payment_amount:,} 円領収しました！")
                    st.rerun()

    # ------------------ 【モード2：部員情報の修正（NEW!）】 ------------------
    elif operation_mode == "✏️ 部員情報の修正":
        st.write("### ✏️ 登録名の変更・学年修正")
        st.info("💡 登録されている部員の名前や学年を直接書き換えることができます。")
        
        selected_name = st.selectbox(
            "修正する部員を選択",
            options=df["部員名"].tolist(),
            key="edit_member_select"
        )
        
        selected_index = df[df["部員名"] == selected_name].index[0]
        selected_member = df.iloc[selected_index]
        
        with st.form("edit_member_form", clear_on_submit=False):
            # 現在の名前が最初から入った状態の入力欄
            new_name = st.text_input("部員名（修正後）", value=selected_member["部員名"])
            new_grade = st.selectbox(
                "学年（修正後）", 
                options=["1年", "2年", "3年", "4年"], 
                index=["1年", "2年", "3年", "4年"].index(selected_member["学年"])
            )
            
            save_button = st.form_submit_button("💾 部員情報を上書き保存")
            
            if save_button:
                if not new_name:
                    st.error("❌ 名前を空欄にすることはできません！")
                # 自分以外の名前と重複していないかチェック
                elif new_name != selected_name and new_name in df["部員名"].values:
                    st.error(f"❌ 「{new_name}」さんは既に別の部員として登録されています。")
                else:
                    # データを上書き更新
                    st.session_state.member_data.at[selected_index, "部員名"] = new_name
                    st.session_state.member_data.at[selected_index, "学年"] = new_grade
                    st.success(f"✏️ {selected_name} さんの情報を更新しました！")
                    st.rerun()

    # ------------------ 【モード3：新入部員の登録】 ------------------
    else:
        st.write("### 🆕 新入部員の登録")
        st.info("💡 初期状態は「未納（残り5,000円）」となります。")
        
        with st.form("add_member_form", clear_on_submit=True):
            add_name = st.text_input("部員名（氏名）")
            add_grade = st.selectbox("学年", options=["1年", "2年", "3年", "4年"])
            
            add_button = st.form_submit_button("➕ 部員を登録")
            
            if add_button:
                if not add_name:
                    st.error("❌ 名前を入力してください！")
                elif add_name in df["部員名"].values:
                    st.error(f"❌ 「{add_name}」さんは既に登録されています。")
                else:
                    new_member = pd.DataFrame([{
                        "部員名": add_name,
                        "学年": add_grade,
                        "現在の支払額（円）": 0,
                        "残りの額（円）": FEES_PER_PERSON,
                        "支払状態": "未納",
                        "最終入金日": "-"
                    }])
                    st.session_state.member_data = pd.concat([df, new_member], ignore_index=True)
                    st.success(f"🎉 {add_name} さんを新しく登録しました！")
                    st.rerun()

st.markdown("---")
st.caption("森山ゼミ（応用情報学研究室）| 組織アセットマネジメント・シミュレーター（部費管理版）")