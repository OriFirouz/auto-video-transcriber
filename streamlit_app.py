"""
Helium Market Intelligence & USP Forecast System
Main Streamlit Application
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
from datetime import datetime
import zipfile
import io

# Import our modules
from src.data_loader import DataLoader
from src.market_analyzer import MarketAnalyzer
from src.realism_checker import RealismChecker
from src.forecast_generator import ForecastGenerator
from src.ai_research import AIResearcher
from src.usp_generator import USPGenerator
from src.ranking_engine import RankingEngine

# Page configuration
st.set_page_config(
    page_title="Helium Market Intelligence",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .top-product {
        background-color: #fff3cd;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 5px solid #ffc107;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'analysis_complete' not in st.session_state:
    st.session_state.analysis_complete = False
if 'ranked_products' not in st.session_state:
    st.session_state.ranked_products = None
if 'all_forecasts' not in st.session_state:
    st.session_state.all_forecasts = {}


def main():
    """Main application"""

    # Header
    st.markdown('<div class="main-header">🧠 Helium Market Intelligence & USP Forecast System</div>', unsafe_allow_html=True)

    st.markdown("""
    ### מערכת AI לזיהוי הזדמנויות רווחיות ב-Amazon FBA

    המערכת מזהה **וריאציות ומוצרים בעלי פוטנציאל רווחי גבוה** עם **ייחוד אמיתי (USP)**
    תוך בדיקת ריאליות מול נתוני שוק אמיתיים.
    """)

    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ הגדרות")

        # API Configuration
        st.subheader("🔑 הגדרות API")

        llm_provider = st.selectbox(
            "ספק AI",
            ["OpenAI", "Claude"],
            help="בחר ספק LLM לניתוח חוסרים והמלצות USP"
        )

        if llm_provider == "OpenAI":
            api_key = st.text_input(
                "OpenAI API Key",
                type="password",
                help="מפתח API של OpenAI (אופציונלי - ניתן להשתמש במשתנה סביבה)"
            )
        else:
            api_key = st.text_input(
                "Anthropic API Key",
                type="password",
                help="מפתח API של Claude (אופציונלי - ניתן להשתמש במשתנה סביבה)"
            )

        st.divider()

        # Analysis parameters
        st.subheader("🎯 פרמטרי ניתוח")

        target_realism_score = st.slider(
            "ציון ריאליות מטרה",
            min_value=60,
            max_value=90,
            value=75,
            help="ציון ריאליות מינימלי לתחזיות"
        )

        min_sexy_score = st.slider(
            "ציון 'סקסיות' מינימלי",
            min_value=60,
            max_value=85,
            value=70,
            help="ציון מינימלי להגדרת מוצר כ'סקסי'"
        )

        top_n_products = st.number_input(
            "מספר מוצרים מובילים",
            min_value=1,
            max_value=10,
            value=4,
            help="כמה מוצרים להציג בתוצאות"
        )

    # Main content area
    st.header("📁 העלאת קובץ נתונים")

    uploaded_file = st.file_uploader(
        "העלה קובץ CSV עשיר מ-Helium/Xray",
        type=['csv'],
        help="קובץ CSV המכיל נתוני מוצרים, מכירות, תחרות ועוד"
    )

    if uploaded_file is not None:
        if st.button("🚀 הפק תחזית 36 חודשים ריאלית", type="primary", use_container_width=True):
            run_analysis(
                uploaded_file,
                llm_provider.lower().replace("openai", "openai").replace("claude", "claude"),
                api_key if api_key else None,
                target_realism_score,
                min_sexy_score,
                top_n_products
            )

    # Display results if analysis is complete
    if st.session_state.analysis_complete and st.session_state.ranked_products is not None:
        display_results(top_n_products, min_sexy_score)


def run_analysis(
    uploaded_file,
    llm_provider: str,
    api_key: str,
    target_realism_score: int,
    min_sexy_score: int,
    top_n: int
):
    """Run the full analysis pipeline"""

    progress_bar = st.progress(0)
    status_text = st.empty()

    try:
        # Step 1: Load data
        status_text.text("📥 טוען נתונים...")
        progress_bar.progress(10)

        # Save uploaded file temporarily
        temp_file = "temp_upload.csv"
        with open(temp_file, "wb") as f:
            f.write(uploaded_file.getvalue())

        loader = DataLoader()
        data = loader.load_enriched_csv(temp_file)

        st.success(f"✅ נטענו {len(data)} מוצרים")

        # Step 2: Market Analysis
        status_text.text("📊 מנתח שוק תחרותי...")
        progress_bar.progress(25)

        analyzer = MarketAnalyzer(data)
        market_analysis = analyzer.analyze_market()

        st.success(f"✅ ניתוח שוק הושלם")

        # Step 3: Initialize AI Researcher
        status_text.text("🤖 מאתחל AI Researcher...")
        progress_bar.progress(35)

        ai_researcher = AIResearcher(
            provider=llm_provider,
            api_key=api_key
        ) if api_key or os.getenv('OPENAI_API_KEY') or os.getenv('ANTHROPIC_API_KEY') else None

        # Step 4: Process each product
        status_text.text("🔍 מעבד מוצרים...")
        progress_bar.progress(40)

        forecast_gen = ForecastGenerator(analyzer)
        realism_checker = RealismChecker(analyzer, max_iterations=5)
        usp_gen = USPGenerator(analyzer, ai_researcher)
        ranking_engine = RankingEngine()

        all_products = []
        all_forecasts = {}

        # Process subset of products (limit for demo)
        products_to_process = min(len(data), 20)

        for idx in range(products_to_process):
            row = data.iloc[idx]

            # Update progress
            progress = 40 + int((idx / products_to_process) * 40)
            progress_bar.progress(progress)
            status_text.text(f"🔍 מעבד מוצר {idx + 1}/{products_to_process}...")

            # Extract product data
            product_data = {
                'asin': row.get('ASIN', f'PROD_{idx}'),
                'title': row.get('Title', 'Unknown'),
                'brand': row.get('Brand', 'Unknown'),
                'price': row.get('Price', 0),
                'revenue': row.get('Revenue', 0),
                'units': row.get('Units', 30),
                'review_count': row.get('Review Count', 0),
                'rating': row.get('Rating', 0),
                'bsr': row.get('BSR', 0)
            }

            # Fill missing data with AI if available
            if ai_researcher:
                try:
                    estimated = ai_researcher.estimate_missing_data(
                        product_data['title'],
                        product_data,
                        {
                            'avg_price': market_analysis['price_analysis'].get('median', 30),
                            'avg_acos': market_analysis['acos_analysis'].get('median', 25)
                        }
                    )

                    product_data['cogs_estimate'] = estimated.get('cogs_estimate', product_data['price'] * 0.3)
                    product_data['acos_cap'] = estimated.get('acos_cap', 25)
                    product_data['ppc_initial_budget'] = estimated.get('ppc_initial_budget', 500)
                    product_data['patent_flag'] = estimated.get('patent_flag', False)

                except Exception as e:
                    st.warning(f"⚠️ AI estimation failed for {product_data['asin']}: {e}")
                    product_data['cogs_estimate'] = product_data['price'] * 0.3
                    product_data['acos_cap'] = 25
                    product_data['ppc_initial_budget'] = 500
            else:
                product_data['cogs_estimate'] = product_data['price'] * 0.3
                product_data['acos_cap'] = 25
                product_data['ppc_initial_budget'] = 500

            # Generate forecast
            forecast = forecast_gen.generate_forecast(product_data)

            # Check and tune realism
            tuned_forecast, assumptions = realism_checker.auto_tune(
                forecast,
                product_data,
                target_score=target_realism_score
            )

            realism_score, _ = realism_checker.check_realism(tuned_forecast, product_data)

            # Generate USP
            usp_data = usp_gen.generate_usp_recommendation(product_data)

            # Calculate investor sexiness
            investor_score = usp_gen.calculate_investor_sexiness_score(
                product_data,
                usp_data,
                tuned_forecast
            )

            # Calculate metrics
            total_revenue_36m = tuned_forecast['revenue'].sum()
            total_profit_36m = tuned_forecast['profit_total'].sum()
            roi_36m = tuned_forecast['roi_cumulative'].iloc[-1] if len(tuned_forecast) > 0 else 0

            # Store product results
            all_products.append({
                'asin': product_data['asin'],
                'title': product_data['title'],
                'brand': product_data['brand'],
                'price': product_data['price'],
                'roi_36m': roi_36m,
                'realism_score': realism_score,
                'investor_sexiness': investor_score,
                'usp_novelty': usp_data.get('novelty_score', 0.5),
                'total_revenue_36m': total_revenue_36m,
                'total_profit_36m': total_profit_36m,
                'usp_formula': usp_data.get('usp_formula', 'N/A'),
                'usp_rationale': usp_data.get('rationale', 'N/A'),
                'target_audience': usp_data.get('target_audience', 'N/A')
            })

            all_forecasts[product_data['asin']] = tuned_forecast

        # Step 5: Rank products
        status_text.text("🏆 מדרג מוצרים...")
        progress_bar.progress(85)

        ranked_df = ranking_engine.rank_products(all_products)

        # Step 6: Generate report
        status_text.text("📝 יוצר דוח...")
        progress_bar.progress(95)

        report = ranking_engine.generate_ranking_report(ranked_df, top_n)

        # Store in session state
        st.session_state.ranked_products = ranked_df
        st.session_state.all_forecasts = all_forecasts
        st.session_state.report = report
        st.session_state.analysis_complete = True

        progress_bar.progress(100)
        status_text.text("✅ ניתוח הושלם!")

        # Clean up
        if os.path.exists(temp_file):
            os.remove(temp_file)

    except Exception as e:
        st.error(f"❌ שגיאה בניתוח: {str(e)}")
        import traceback
        st.code(traceback.format_exc())


def display_results(top_n: int, min_sexy_score: float):
    """Display analysis results"""

    st.header("📊 תוצאות הניתוח")

    ranked_df = st.session_state.ranked_products
    report = st.session_state.report

    # Display message
    st.info(report['message'])

    # Statistics overview
    st.subheader("📈 סטטיסטיקות כלליות")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("מוצרים נותחו", report['products_analyzed'])

    with col2:
        st.metric("מוצרים 'סקסיים'", report['sexy_products_found'])

    with col3:
        st.metric("ציון ממוצע", f"{report['statistics']['avg_total_score']:.1f}")

    with col4:
        st.metric("ROI ממוצע", f"{report['statistics']['avg_roi_36m']:.1f}%")

    # Top products table
    st.subheader(f"⭐ Top {top_n} מוצרים מובילים")

    if len(report['top_products']) > 0:
        # Display as formatted table
        display_df = pd.DataFrame(report['top_products'])

        # Format columns
        display_df['price'] = display_df['price'].apply(lambda x: f"${x:.2f}")
        display_df['roi_36m'] = display_df['roi_36m'].apply(lambda x: f"{x:.1f}%")
        display_df['total_score'] = display_df['total_score'].apply(lambda x: f"{x:.1f}")
        display_df['total_revenue_36m'] = display_df['total_revenue_36m'].apply(lambda x: f"${x:,.0f}")
        display_df['total_profit_36m'] = display_df['total_profit_36m'].apply(lambda x: f"${x:,.0f}")

        st.dataframe(
            display_df[[
                'rank', 'title', 'brand', 'price', 'total_score',
                'roi_36m', 'total_revenue_36m', 'total_profit_36m'
            ]],
            use_container_width=True,
            hide_index=True
        )

        # Detailed view for each top product
        st.subheader("🔍 פירוט מוצרים מובילים")

        for product in report['top_products']:
            with st.expander(f"⭐ {product['title'][:60]}..."):
                col1, col2 = st.columns([2, 1])

                with col1:
                    st.markdown(f"**ASIN:** {product['asin']}")
                    st.markdown(f"**מותג:** {product['brand']}")
                    st.markdown(f"**מחיר:** ${product['price']:.2f}")

                    st.markdown("---")

                    st.markdown("**🎯 USP (ייחוד):**")
                    st.markdown(f"_{product['usp_formula']}_")

                    st.markdown(f"**קהל יעד:** {product['target_audience']}")

                    st.markdown(f"**נימוק:** {product['usp_rationale']}")

                with col2:
                    st.metric("ציון כולל", f"{product['total_score']:.1f}")
                    st.metric("ROI 36M", f"{product['roi_36m']:.1f}%")
                    st.metric("ריאליות", f"{product['realism_score']:.1f}")
                    st.metric("סקסיות", f"{product['investor_sexiness']:.1f}")

                # Display forecast chart for this product
                if product['asin'] in st.session_state.all_forecasts:
                    display_forecast_chart(product['asin'], st.session_state.all_forecasts[product['asin']])

    else:
        st.warning("לא נמצאו מוצרים 'סקסיים' שעומדים בקריטריונים")

    # Comparison charts
    if len(report['top_products']) > 0:
        st.subheader("📊 השוואה ויזואלית")

        chart_data = RankingEngine().create_comparison_chart_data(pd.DataFrame(report['top_products']))

        # Score comparison
        fig = go.Figure()

        fig.add_trace(go.Bar(
            name='ROI Score',
            x=chart_data['products'],
            y=chart_data['roi_scores']
        ))

        fig.add_trace(go.Bar(
            name='Realism',
            x=chart_data['products'],
            y=chart_data['realism_scores']
        ))

        fig.add_trace(go.Bar(
            name='Investor Appeal',
            x=chart_data['products'],
            y=chart_data['investor_scores']
        ))

        fig.add_trace(go.Bar(
            name='USP Novelty',
            x=chart_data['products'],
            y=chart_data['usp_scores']
        ))

        fig.update_layout(
            title="השוואת ציונים",
            barmode='group',
            height=400,
            xaxis_tickangle=-45
        )

        st.plotly_chart(fig, use_container_width=True)

    # Download section
    st.subheader("💾 הורדת תוצאות")

    col1, col2, col3 = st.columns(3)

    with col1:
        # Download ranking CSV
        csv = ranked_df.to_csv(index=False)
        st.download_button(
            label="📥 הורד דירוג (CSV)",
            data=csv,
            file_name=f"ranking_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

    with col2:
        # Download all forecasts as ZIP
        if st.button("📦 הורד כל התחזיות (ZIP)"):
            zip_buffer = io.BytesIO()

            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                for asin, forecast in st.session_state.all_forecasts.items():
                    csv_data = forecast.to_csv(index=False)
                    zip_file.writestr(f"forecast_{asin}.csv", csv_data)

            zip_buffer.seek(0)

            st.download_button(
                label="💾 שמור ZIP",
                data=zip_buffer,
                file_name=f"forecasts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                mime="application/zip"
            )

    # What-if simulator
    st.subheader("🎮 סימולטור 'מה אם'")

    if len(report['top_products']) > 0:
        selected_product = st.selectbox(
            "בחר מוצר לסימולציה",
            [p['title'][:60] for p in report['top_products']]
        )

        if selected_product:
            display_what_if_simulator(selected_product, report['top_products'])


def display_forecast_chart(asin: str, forecast: pd.DataFrame):
    """Display forecast chart for a product"""

    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=('Revenue & Profit', 'ROI', 'Units Sold', 'Reviews'),
        vertical_spacing=0.15,
        horizontal_spacing=0.1
    )

    months = list(range(1, len(forecast) + 1))

    # Revenue & Profit
    fig.add_trace(
        go.Scatter(x=months, y=forecast['revenue'], name='Revenue', line=dict(color='blue')),
        row=1, col=1
    )
    fig.add_trace(
        go.Scatter(x=months, y=forecast['profit_total'], name='Profit', line=dict(color='green')),
        row=1, col=1
    )

    # ROI
    fig.add_trace(
        go.Scatter(x=months, y=forecast['roi_cumulative'], name='Cumulative ROI', line=dict(color='purple')),
        row=1, col=2
    )

    # Units
    fig.add_trace(
        go.Scatter(x=months, y=forecast['units'], name='Units', line=dict(color='orange'), fill='tozeroy'),
        row=2, col=1
    )

    # Reviews
    fig.add_trace(
        go.Scatter(x=months, y=forecast['reviews_cum'], name='Reviews', line=dict(color='red')),
        row=2, col=2
    )

    fig.update_layout(height=600, showlegend=False)
    fig.update_xaxes(title_text="Month")

    st.plotly_chart(fig, use_container_width=True)


def display_what_if_simulator(selected_product: str, top_products: list):
    """Display what-if simulator"""

    # Find product
    product = None
    for p in top_products:
        if p['title'][:60] == selected_product:
            product = p
            break

    if not product:
        return

    st.markdown("**שנה פרמטרים וראה השפעה על רווחיות:**")

    col1, col2, col3 = st.columns(3)

    with col1:
        new_price = st.number_input(
            "מחיר ($)",
            min_value=1.0,
            value=float(product['price']),
            step=1.0
        )

    with col2:
        price_change = ((new_price - product['price']) / product['price']) * 100
        st.metric("שינוי מחיר", f"{price_change:+.1f}%")

    # Simple simulation (approximate)
    # Revenue changes proportionally to price
    # Profit changes more dramatically

    new_revenue = product['total_revenue_36m'] * (new_price / product['price'])
    new_profit = product['total_profit_36m'] * (new_price / product['price']) * 1.2  # Amplified effect

    st.markdown("**תוצאות סימולציה:**")

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "הכנסה 36M",
            f"${new_revenue:,.0f}",
            delta=f"${new_revenue - product['total_revenue_36m']:,.0f}"
        )

    with col2:
        st.metric(
            "רווח 36M",
            f"${new_profit:,.0f}",
            delta=f"${new_profit - product['total_profit_36m']:,.0f}"
        )


if __name__ == "__main__":
    main()
