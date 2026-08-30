import streamlit as st
import pandas as pd
import plotly.express as px
import kagglehub
import os
import shutil

st.set_page_config(page_title="FIFA World Cup Analytics", layout="wide")
st.title("⚽ FIFA World Cup 履歴＆プレー詳細分析")

# ==========================================
# 1. データの自動ダウンロードと読み込み・加工
# ==========================================
@st.cache_data(ttl=86400)
def load_and_process_data():
    dataset_handle = "martj42/international-football-results-from-1872-to-2017"
    
    cache_dir = os.path.expanduser("~/.cache/kagglehub")
    if os.path.exists(cache_dir):
        try:
            shutil.rmtree(cache_dir)
        except Exception:
            pass
            
    try:
        download_path = kagglehub.dataset_download(dataset_handle, force_download=True)
    except Exception as e:
        st.error(f"Kaggleからのデータ取得に失敗しました: {e}")
        st.stop()
        
    results_file = os.path.join(download_path, "results.csv")
    goals_file = os.path.join(download_path, "goalscorers.csv")
    shootouts_file = os.path.join(download_path, "shootouts.csv")
    
    df_results = pd.read_csv(results_file)
    df_goals = pd.read_csv(goals_file)
    df_shootouts = pd.read_csv(shootouts_file)
    
    df_results['home_score'] = pd.to_numeric(df_results['home_score'], errors='coerce')
    df_results['away_score'] = pd.to_numeric(df_results['away_score'], errors='coerce')
    df_results = df_results.dropna(subset=['home_score', 'away_score'])
    
    df_results['home_score'] = df_results['home_score'].astype('int64')
    df_results['away_score'] = df_results['away_score'].astype('int64')
    
    df_results['date'] = pd.to_datetime(df_results['date'])
    df_goals['date'] = pd.to_datetime(df_goals['date'])
    df_shootouts['date'] = pd.to_datetime(df_shootouts['date'])
    
    df_wc_results = df_results[df_results['tournament'] == 'FIFA World Cup'].copy()
    df_wc_results['Year'] = df_wc_results['date'].dt.year
    
    df_wc_results['home_points'] = 0
    df_wc_results['away_points'] = 0
    df_wc_results.loc[df_wc_results['home_score'] > df_wc_results['away_score'], 'home_points'] = 3
    df_wc_results.loc[df_wc_results['away_score'] > df_wc_results['home_score'], 'away_points'] = 3
    df_wc_results.loc[df_wc_results['home_score'] == df_wc_results['away_score'], 'home_points'] = 1
    df_wc_results.loc[df_wc_results['home_score'] == df_wc_results['away_score'], 'away_points'] = 1
    
    df_wc_goals = pd.merge(df_goals, df_wc_results[['date', 'home_team', 'away_team', 'Year']], on=['date', 'home_team', 'away_team'], how='inner')
    df_wc_shootouts = pd.merge(df_shootouts, df_wc_results[['date', 'home_team', 'away_team', 'Year']], on=['date', 'home_team', 'away_team'], how='inner')
    
    return df_wc_results, df_wc_goals, df_wc_shootouts

df_wc_results, df_wc_goals, df_wc_shootouts = load_and_process_data()

# グラフ共通で使う「実際のW杯開催年」の計算
actual_wc_years = sorted(df_wc_results['Year'].unique())
latest_year = max(actual_wc_years) if actual_wc_years else 2026
idx = actual_wc_years.index(latest_year) if latest_year in actual_wc_years else len(actual_wc_years)-1
start_idx = max(0, idx - 9)
initial_min_year = actual_wc_years[start_idx]

# ==========================================
# 2. タブメニューの構築
# ==========================================
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📈 全参加国の成績推移比較", "🔍 特定国の詳細・対戦表", "🏆 歴代個人ゴールランキング", "🎯 PK戦分析", "👑 歴代大会の最終結果"])

# ------------------------------------------
# タブ1: 複数国のW杯総得点・成績の推移比較
# ------------------------------------------
with tab1:
    st.header("📈 全参加国の成績推移比較")
    st.caption("※複数国を選択して、W杯の歴史におけるゴール数や勝ち点の推移を比較できます。")

    all_countries_tab1 = sorted(df_wc_results['home_team'].unique())
    selected_teams = st.multiselect(
        "比較する国を選択してください（複数選択可）", 
        all_countries_tab1, 
        default=["Brazil", "Germany", "Argentina", "Japan"]
    )

    if selected_teams:
        goals_data = []
        points_data = []

        for team in selected_teams:
            team_matches = df_wc_results[(df_wc_results['home_team'] == team) | (df_wc_results['away_team'] == team)]
            for year in sorted(team_matches['Year'].unique()):
                year_matches = team_matches[team_matches['Year'] == year]
                h_goals = year_matches[year_matches['home_team'] == team]['home_score'].sum()
                a_goals = year_matches[year_matches['away_team'] == team]['away_score'].sum()
                total_goals = h_goals + a_goals
                
                h_pts = year_matches[year_matches['home_team'] == team]['home_points'].sum()
                a_pts = year_matches[year_matches['away_team'] == team]['away_points'].sum()
                total_pts = h_pts + a_pts
                
                goals_data.append({'Year': year, 'Team': team, 'Total Goals': total_goals})
                points_data.append({'Year': year, 'Team': team, 'Total Points': total_pts})

        df_goals_trend = pd.DataFrame(goals_data)
        df_points_trend = pd.DataFrame(points_data)

        st.subheader("⚽ 大会ごとの総ゴール数推移比較")
        if not df_goals_trend.empty:
            fig_total_goals = px.line(df_goals_trend, x='Year', y='Total Goals', color='Team', markers=True,
                                       labels={'Year': '開催年', 'Total Goals': '総ゴール数', 'Team': '国名'})
            fig_total_goals.update_xaxes(
                tickmode='array', tickvals=actual_wc_years,
                range=[initial_min_year - 2, latest_year + 2], rangeslider=dict(visible=True)
            )
            fig_total_goals.update_layout(height=500)
            st.plotly_chart(fig_total_goals, use_container_width=True)

        st.subheader("💎 大会ごとの総獲得勝ち点推移比較")
        if not df_points_trend.empty:
            fig_total_points = px.line(df_points_trend, x='Year', y='Total Points', color='Team', markers=True,
                                        labels={'Year': '開催年', 'Total Points': '総獲得勝ち点', 'Team': '国名'})
            fig_total_points.update_xaxes(
                tickmode='array', tickvals=actual_wc_years,
                range=[initial_min_year - 2, latest_year + 2], rangeslider=dict(visible=True)
            )
            fig_total_points.update_layout(height=500)
            st.plotly_chart(fig_total_points, use_container_width=True)
    else:
        st.info("比較する国を上のボックスから選択してください。")

# ------------------------------------------
# タブ2: 特定国の詳細・対戦表
# ------------------------------------------
with tab2:
    st.header("🔍 国別の歴史データと対戦結果")
    all_countries_tab2 = sorted(list(set(df_wc_results['home_team'].unique()) | set(df_wc_results['away_team'].unique())))
    selected_country = st.selectbox("分析したい国を1つ選択してください", all_countries_tab2, index=all_countries_tab2.index("Japan") if "Japan" in all_countries_tab2 else 0)
    
    country_results = df_wc_results[(df_wc_results['home_team'] == selected_country) | (df_wc_results['away_team'] == selected_country)].copy()
    country_results = country_results.sort_values(by='date', ascending=False)
    
    # 🌟 バグ修正：選んだ1国だけのゴール統計を正しく集計
    country_goals_data = []
    for year in sorted(country_results['Year'].unique()):
        year_matches = country_results[country_results['Year'] == year]
        h_goals = year_matches[year_matches['home_team'] == selected_country]['home_score'].sum()
        a_goals = year_matches[year_matches['away_team'] == selected_country]['away_score'].sum()
        country_goals_data.append({'Year': year, 'Total Goals': h_goals + a_goals})
    df_single_country_goals = pd.DataFrame(country_goals_data)
    
    st.subheader(f"📈 {selected_country} の大会ごとの総ゴール数推移")
    if not df_single_country_goals.empty:
        fig_single_goals = px.line(df_single_country_goals, x='Year', y='Total Goals', markers=True, text='Total Goals',
                                   labels={'Year': '開催年', 'Total Goals': '総ゴール数'})
        fig_single_goals.update_traces(textposition="top center")
        fig_single_goals.update_xaxes(
            tickmode='array', tickvals=actual_wc_years,
            range=[initial_min_year - 2, latest_year + 2], rangeslider=dict(visible=True)
        )
        fig_single_goals.update_layout(height=500)
        st.plotly_chart(fig_single_goals, use_container_width=True)

    def highlight_wins(row):
        color = [''] * len(row)
        is_home_win = (row['home_team'] == selected_country and row['home_score'] > row['away_score'])
        is_away_win = (row['away_team'] == selected_country and row['away_score'] > row['home_score'])
        if is_home_win or is_away_win:
            color = ['background-color: #d4edda; color: #155724; font-weight: bold;'] * len(row)
        return color

    st.subheader("📋 過去の全対戦ルートとスコア一覧（勝利試合は緑色で表示）")
    display_df = country_results[['Year', 'date', 'home_team', 'away_team', 'home_score', 'away_score']].copy()
    display_df['date'] = display_df['date'].dt.strftime('%Y-%m-%d')
    styled_df = (display_df.style
                 .apply(highlight_wins, axis=1)
                 .format({'home_score': '{:d}', 'away_score': '{:d}'}))
    st.dataframe(styled_df, use_container_width=True)

# ------------------------------------------
# タブ3: ゴールランキング
# ------------------------------------------
with tab3:
    st.header("🥇 W杯 ゴールランキング詳細")
    ranking_type = st.radio("ランキングの種類を選択してください", ["歴代通算ランキング", "大会別（年別）ランキング"], horizontal=True)
    
    if ranking_type == "歴代通算ランキング":
        st.subheader("🏆 歴代個人通算ゴールランキング (Top 20)")
        top_scorers = df_wc_goals.groupby(['scorer', 'team']).size().reset_index(name='Goals').sort_values(by='Goals', ascending=False).head(20)
        fig_rank = px.bar(top_scorers, x='Goals', y='scorer', color='team', orientation='h', text='Goals',
                          labels={'scorer': '選手名', 'Goals': '得点数', 'team': '国名'})
        fig_rank.update_layout(yaxis={'categoryorder':'total ascending'}, height=600)
        st.plotly_chart(fig_rank, use_container_width=True)
    else:
        st.subheader("📅 大会別の得点ランキング")
        available_years = sorted(df_wc_goals['Year'].unique(), reverse=True)
        selected_year = st.selectbox("大会（年）を選択してください", available_years)
        
        df_year_goals = df_wc_goals[df_wc_goals['Year'] == selected_year]
        year_scorers = df_year_goals.groupby(['scorer', 'team']).size().reset_index(name='Goals').sort_values(by='Goals', ascending=False)
        
        if not year_scorers.empty:
            top_year_scorers = year_scorers.head(15)
            fig_year_rank = px.bar(top_year_scorers, x='Goals', y='scorer', color='team', orientation='h', text='Goals',
                                   title=f"{selected_year}年大会 得点ランキング (上位)",
                                   labels={'scorer': '選手名', 'Goals': '得点数', 'team': '国名'})
            fig_year_rank.update_layout(yaxis={'categoryorder':'total ascending'}, height=500)
            st.plotly_chart(fig_year_rank, use_container_width=True)
            st.write(f"📊 {selected_year}年大会 全得点者一覧")
            st.dataframe(year_scorers, use_container_width=True, hide_index=True)
        else:
            st.info(f"{selected_year}年大会のゴール詳細データがまだ登録されていません。")

# ------------------------------------------
# タブ4: PK戦分析
# ------------------------------------------
with tab4:
    st.header("🎯 歴代W杯のPK戦データ")
    if not df_wc_shootouts.empty:
        winner_counts = df_wc_shootouts['winner'].value_counts().reset_index(name='Wins')
        winner_counts.columns = ['Country', 'Wins']
        fig_shootout = px.bar(winner_counts, x='Wins', y='Country', orientation='h', color='Wins', color_continuous_scale='Reds')
        st.plotly_chart(fig_shootout, use_container_width=True)
        st.dataframe(df_wc_shootouts[['Year', 'date', 'home_team', 'away_team', 'winner']], use_container_width=True, hide_index=True)

# ------------------------------------------
# タブ5: 歴代大会の最終結果
# ------------------------------------------
with tab5:
    st.header("👑 歴代W杯のトップ4（優勝・準優勝・3位・4位）")
    st.caption("※FIFA公式記録に基づく正確な歴代順位データです。")

    official_rankings = {
        2022: {"Winner": "Argentina", "Runner-Up": "France", "Third": "Croatia", "Fourth": "Morocco"},
        2018: {"Winner": "France", "Runner-Up": "Croatia", "Third": "Belgium", "Fourth": "England"},
        2014: {"Winner": "Germany", "Runner-Up": "Argentina", "Third": "Netherlands", "Fourth": "Brazil"},
        2010: {"Winner": "Spain", "Runner-Up": "Netherlands", "Third": "Germany", "Fourth": "Uruguay"},
        2006: {"Winner": "Italy", "Runner-Up": "France", "Third": "Germany", "Fourth": "Portugal"},
        2002: {"Winner": "Brazil", "Runner-Up": "Germany", "Third": "Turkey", "Fourth": "South Korea"},
        1998: {"Winner": "France", "Runner-Up": "Brazil", "Third": "Croatia", "Fourth": "Netherlands"},
        1994: {"Winner": "Brazil", "Runner-Up": "Italy", "Third": "Sweden", "Fourth": "Bulgaria"},
        1990: {"Winner": "West Germany", "Runner-Up": "Argentina", "Third": "Italy", "Fourth": "England"},
        1986: {"Winner": "Argentina", "Runner-Up": "West Germany", "Third": "France", "Fourth": "Belgium"},
        1982: {"Winner": "Italy", "Runner-Up": "West Germany", "Third": "Poland", "Fourth": "France"},
        1978: {"Winner": "Argentina", "Runner-Up": "Netherlands", "Third": "Brazil", "Fourth": "Italy"},
        1974: {"Winner": "West Germany", "Runner-Up": "Netherlands", "Third": "Poland", "Fourth": "Brazil"},
        1970: {"Winner": "Brazil", "Runner-Up": "Italy", "Third": "West Germany", "Fourth": "Uruguay"},
        1966: {"Winner": "England", "Runner-Up": "West Germany", "Third": "Portugal", "Fourth": "Soviet Union"},
        1962: {"Winner": "Brazil", "Runner-Up": "Czechoslovakia", "Third": "Chile", "Fourth": "Yugoslavia"},
        1958: {"Winner": "Brazil", "Runner-Up": "Sweden", "Third": "France", "Fourth": "West Germany"},
        1954: {"Winner": "West Germany", "Runner-Up": "Hungary", "Third": "Austria", "Fourth": "Uruguay"},
        1950: {"Winner": "Uruguay", "Runner-Up": "Brazil", "Third": "Sweden", "Fourth": "Spain"},
        1938: {"Winner": "Italy", "Runner-Up": "Hungary", "Third": "Brazil", "Fourth": "Sweden"},
        1934: {"Winner": "Italy", "Runner-Up": "Czechoslovakia", "Third": "Germany", "Fourth": "Austria"},
        1930: {"Winner": "Uruguay", "Runner-Up": "Argentina", "Third": "USA", "Fourth": "Yugoslavia"}
    }

    history_records = []
    for year in sorted(df_wc_results['Year'].unique(), reverse=True):
        if year in official_rankings:
            res = official_rankings[year]
            winner, runner_up, third, fourth = res["Winner"], res["Runner-Up"], res["Third"], res["Fourth"]
        else:
            winner, runner_up, third, fourth = "Coming Soon...", "Coming Soon...", "Coming Soon...", "Coming Soon..."

        history_records.append({
            "大会（年）": f"🏆 {year}年 大会", "🥇 優勝": winner, "🥈 準優勝": runner_up, "🥉 3位": third, "🏅 4位": fourth
        })

    df_history = pd.DataFrame(history_records)
    st.dataframe(df_history, use_container_width=True, hide_index=True)
    
    st.subheader("⭐ 国別の歴代優勝回数（公式記録）")
    df_history_clean = df_history.copy()
    df_history_clean['🥇 優勝'] = df_history_clean['🥇 優勝'].replace({"West Germany": "Germany"})
    
    df_wins = df_history_clean[df_history_clean['🥇 優勝'] != "Coming Soon..."]['🥇 優勝'].value_counts().reset_index()
    df_wins.columns = ['国名', '🏆 優勝回数']
    
    if not df_wins.empty:
        fig_wins = px.bar(df_wins, x='🏆 優勝回数', y='国名', orientation='h', text='🏆 優勝回数', color='🏆 優勝回数', color_continuous_scale='blues')
        fig_wins.update_layout(yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig_wins, use_container_width=True)
    else:
        st.info("表示できる優勝データがありません。")