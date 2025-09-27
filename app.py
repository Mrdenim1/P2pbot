import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import json
import os
from binance_p2p_scanner import BinanceP2PScanner
from okx_p2p_scanner import OKXPTCPScanner
from binance_spot_scanner import BinanceSpotScanner
from data_manager import DataManager
from market_analyzer import MarketAnalyzer
from telegram_notifications import get_telegram_notifier, configure_telegram
from streamlit_autorefresh import st_autorefresh

st_autorefresh(interval=5000, key="refresh")

def safe_datetime_format(dt_value, format_str='%m/%d %H:%M'):
    """Safely format datetime value whether it's a datetime object or ISO string"""
    if isinstance(dt_value, str):
        try:
            dt_obj = datetime.fromisoformat(dt_value)
            return dt_obj.strftime(format_str)
        except (ValueError, TypeError):
            return dt_value
    elif isinstance(dt_value, datetime):
        return dt_value.strftime(format_str)
    else:
        return str(dt_value)

def safe_datetime_obj(dt_value):
    """Safely convert datetime value to datetime object"""
    if isinstance(dt_value, str):
        try:
            return datetime.fromisoformat(dt_value)
        except (ValueError, TypeError):
            return datetime.now()
    elif isinstance(dt_value, datetime):
        return dt_value
    else:
        return datetime.now()

# Initialize session state
if 'binance_scanner' not in st.session_state:
    st.session_state.binance_scanner = BinanceP2PScanner()
    st.session_state.okx_scanner = OKXPTCPScanner()
    st.session_state.spot_scanner = BinanceSpotScanner()
    st.session_state.data_manager = DataManager()
    st.session_state.market_analyzer = MarketAnalyzer()
    st.session_state.scanning_active = False
    st.session_state.last_scan_time = None
    st.session_state.alerts_enabled = False
    st.session_state.alert_threshold_min = 0.5
    st.session_state.alert_threshold_max = 5.0
    st.session_state.alert_history = []
    st.session_state.selected_asset = 'USDT'
    st.session_state.selected_fiat = 'PEN'
    st.session_state.full_scan_active = False
    st.session_state.last_full_scan_stats = None
    st.session_state.active_tab = 'binance_p2p'
    # Telegram notifications
    st.session_state.telegram_notifier = get_telegram_notifier()
    st.session_state.telegram_enabled = False
    st.session_state.telegram_bot_token = ''
    st.session_state.telegram_chat_id = ''
    st.session_state.telegram_min_spread = 1.0

def check_alert_thresholds(spread_data):
    """Check if spread data triggers any alerts"""
    if not st.session_state.alerts_enabled:
        return

    spread_percentage = spread_data['spread_percentage']

    if (st.session_state.alert_threshold_min <= spread_percentage <= st.session_state.alert_threshold_max):
        alert = {
            'timestamp': datetime.now(),
            'spread_percentage': spread_percentage,
            'buy_price': spread_data['buy_offer']['price'],
            'sell_price': spread_data['sell_offer']['price'],
            'buy_trader': spread_data['buy_offer']['trader'],
            'sell_trader': spread_data['sell_offer']['trader'],
            'market': spread_data.get('market', 'Unknown'),
            'type': 'spread_alert'
        }

        st.session_state.alert_history.insert(0, alert)
        if len(st.session_state.alert_history) > 50:
            st.session_state.alert_history = st.session_state.alert_history[:50]

        # Send Telegram notification if enabled and configured
        if (st.session_state.telegram_enabled and 
            hasattr(st.session_state, 'telegram_configured') and 
            st.session_state.telegram_configured and
            abs(spread_percentage) >= st.session_state.telegram_min_spread):
            
            try:
                # Prepare data for Telegram notification
                telegram_data = {
                    'asset': st.session_state.selected_asset,
                    'fiat': st.session_state.selected_fiat,
                    'spread_percentage': spread_percentage,
                    'buy_price': spread_data['buy_offer']['price'],
                    'sell_price': spread_data['sell_offer']['price'],
                    'buy_platform': spread_data.get('market', 'P2P'),
                    'sell_platform': spread_data.get('market', 'P2P')
                }
                
                # Send the alert
                result = st.session_state.telegram_notifier.send_arbitrage_alert(
                    telegram_data, 
                    market_type=spread_data.get('market', 'P2P'),
                    min_spread_threshold=st.session_state.telegram_min_spread
                )
                
                if result['success']:
                    print(f"✅ Telegram alert sent for {spread_percentage:.2f}% spread")
                else:
                    print(f"❌ Telegram alert failed: {result['error']}")
                    
            except Exception as e:
                print(f"❌ Error sending Telegram alert: {str(e)}")

        pair = spread_data.get('pair', 'USDT/PEN')
        fiat_symbol = spread_data.get('fiat', 'PEN')
        market = spread_data.get('market', 'Unknown')
        st.success(f"🚨 SPREAD ALERT! {spread_percentage:.3f}% spread detected in {market} {pair} - Buy: {fiat_symbol} {spread_data['buy_offer']['price']:.4f}, Sell: {fiat_symbol} {spread_data['sell_offer']['price']:.4f}")

def perform_binance_scan():
    """Perform Binance P2P scan"""
    try:
        asset = st.session_state.selected_asset
        fiat = st.session_state.selected_fiat

        buy_offers = st.session_state.binance_scanner.get_p2p_offers('BUY', asset=asset, fiat=fiat)
        sell_offers = st.session_state.binance_scanner.get_p2p_offers('SELL', asset=asset, fiat=fiat)

        best_spread = st.session_state.binance_scanner.calculate_best_spread(buy_offers, sell_offers, asset=asset, fiat=fiat)

        if best_spread:
            best_spread['market'] = 'Binance P2P'
            st.session_state.data_manager.add_spread_data(best_spread)
            check_alert_thresholds(best_spread)

        return True
    except Exception as e:
        st.error(f"Error during Binance P2P scanning: {str(e)}")
        return False

def perform_okx_scan():
    """Perform OKX P2P scan"""
    try:
        asset = st.session_state.selected_asset
        fiat = st.session_state.selected_fiat

        buy_offers = st.session_state.okx_scanner.get_p2p_offers('BUY', asset=asset, fiat=fiat)
        sell_offers = st.session_state.okx_scanner.get_p2p_offers('SELL', asset=asset, fiat=fiat)

        best_spread = st.session_state.okx_scanner.calculate_best_spread(buy_offers, sell_offers, asset=asset, fiat=fiat)

        if best_spread:
            best_spread['market'] = 'OKX P2P'
            st.session_state.data_manager.add_spread_data(best_spread)
            check_alert_thresholds(best_spread)

        return True
    except Exception as e:
        st.error(f"Error during OKX P2P scanning: {str(e)}")
        return False

def perform_spot_analysis():
    """Perform spot market analysis"""
    try:
        asset = st.session_state.selected_asset
        fiat = st.session_state.selected_fiat

        # Get spot price
        spot_price = st.session_state.spot_scanner.get_spot_price(asset, fiat)
        
        if spot_price:
            # Get latest P2P prices
            binance_p2p_data = st.session_state.data_manager.get_latest_spreads_by_market('Binance P2P', limit=1)
            okx_p2p_data = st.session_state.data_manager.get_latest_spreads_by_market('OKX P2P', limit=1)
            
            # Calculate premium/discount
            spot_analysis = st.session_state.market_analyzer.analyze_spot_premium(
                spot_price, binance_p2p_data, okx_p2p_data, asset, fiat
            )
            
            if spot_analysis:
                st.session_state.data_manager.add_spot_analysis(spot_analysis)

        return True
    except Exception as e:
        st.error(f"Error during spot analysis: {str(e)}")
        return False

def perform_all_scans():
    """Perform all market scans"""
    perform_binance_scan()
    perform_okx_scan()
    perform_spot_analysis()
    st.session_state.last_scan_time = datetime.now()

# Page configuration
st.set_page_config(
    page_title="Enhanced P2P Arbitrage Dashboard",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Main title
current_pair = f"{st.session_state.selected_asset}/{st.session_state.selected_fiat}"
st.title(f"💰 Enhanced P2P Arbitrage Dashboard - {current_pair}")

# Sidebar controls
with st.sidebar:
    st.header("🔧 Controls")

    # Currency Pair Selection
    st.subheader("💱 Currency Pair")
    
    supported_pairs = st.session_state.binance_scanner.get_supported_pairs()

    col1, col2 = st.columns(2)
    with col1:
        st.session_state.selected_asset = st.selectbox(
            "Crypto:",
            supported_pairs['assets'],
            index=supported_pairs['assets'].index(st.session_state.selected_asset),
            help="Select cryptocurrency to monitor"
        )

    with col2:
        st.session_state.selected_fiat = st.selectbox(
            "Fiat:",
            supported_pairs['fiats'],
            index=supported_pairs['fiats'].index(st.session_state.selected_fiat),
            help="Select fiat currency to monitor"
        )

    st.info(f"🎯 Current pair: {st.session_state.selected_asset}/{st.session_state.selected_fiat}")
    st.divider()

    # Scanning controls
    st.subheader("🔍 Scanning Options")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Quick Scan", help="Scan all markets"):
            with st.spinner("Scanning all markets..."):
                perform_all_scans()
                st.success("All scans completed!")
            st.rerun()

    with col2:
        if st.button("📊 Spot Analysis", help="Analyze spot premiums"):
            with st.spinner("Analyzing spot markets..."):
                if perform_spot_analysis():
                    st.success("Spot analysis completed!")
            st.rerun()

    # Auto-scanning controls
    st.subheader("⚡ Auto-Scanning")
    monitoring_interval = st.selectbox(
        "Auto-scan interval:",
        ["Disabled", "30 seconds", "1 minute", "2 minutes", "5 minutes"],
        index=1 if st.session_state.scanning_active else 0
    )

    st.session_state.scanning_active = monitoring_interval != "Disabled"

    # Auto-scan logic
    if st.session_state.scanning_active:
        interval_seconds = {
            "30 seconds": 30,
            "1 minute": 60,
            "2 minutes": 120,
            "5 minutes": 300
        }.get(monitoring_interval, 60)

        if 'last_auto_scan' not in st.session_state:
            st.session_state.last_auto_scan = datetime.now() - timedelta(seconds=interval_seconds)

        time_since_last = (datetime.now() - st.session_state.last_auto_scan).total_seconds()

        if time_since_last >= interval_seconds:
            with st.spinner(f"Auto-scanning... (every {monitoring_interval})"):
                perform_all_scans()
                st.session_state.last_auto_scan = datetime.now()
                st.success(f"Auto-scan completed! Next scan in {monitoring_interval}")
            st.rerun()

    # Status indicators
    st.header("📊 Status")
    if st.session_state.scanning_active:
        st.success("🟢 Auto-scanning Active")
        if 'last_auto_scan' in st.session_state:
            time_since = (datetime.now() - st.session_state.last_auto_scan).total_seconds()
            st.info(f"⏱️ Last auto-scan: {int(time_since)}s ago")
    else:
        st.info("⏸️ Auto-scanning Disabled")

    if st.session_state.last_scan_time:
        st.info(f"📊 Last scan: {st.session_state.last_scan_time.strftime('%H:%M:%S')}")

    # Alert Configuration
    st.header("🚨 Alert Settings")
    st.session_state.alerts_enabled = st.checkbox(
        "Enable Spread Alerts",
        value=st.session_state.alerts_enabled,
        help="Get notified when spreads meet your criteria"
    )

    if st.session_state.alerts_enabled:
        st.session_state.alert_threshold_min = st.number_input(
            "Minimum Spread % for Alert:",
            min_value=0.0,
            max_value=10.0,
            value=st.session_state.alert_threshold_min,
            step=0.1,
            format="%.1f"
        )

        st.session_state.alert_threshold_max = st.number_input(
            "Maximum Spread % for Alert:",
            min_value=st.session_state.alert_threshold_min,
            max_value=20.0,
            value=st.session_state.alert_threshold_max,
            step=0.1,
            format="%.1f"
        )

        st.info(f"🎯 Alert range: {st.session_state.alert_threshold_min:.1f}% - {st.session_state.alert_threshold_max:.1f}%")

    # Telegram Notifications
    st.divider()
    st.header("📱 Telegram Alerts")
    
    st.session_state.telegram_enabled = st.checkbox(
        "Enable Telegram Notifications",
        value=st.session_state.telegram_enabled,
        help="Get arbitrage alerts sent to your Telegram"
    )
    
    if st.session_state.telegram_enabled:
        col1, col2 = st.columns(2)
        
        with col1:
            new_bot_token = st.text_input(
                "Bot Token:",
                value=st.session_state.telegram_bot_token,
                type="password",
                help="Create a bot with @BotFather and get the token"
            )
            
        with col2:
            new_chat_id = st.text_input(
                "Chat ID:",
                value=st.session_state.telegram_chat_id,
                help="Get your chat ID from @userinfobot"
            )
        
        # Update credentials if changed
        if new_bot_token != st.session_state.telegram_bot_token or new_chat_id != st.session_state.telegram_chat_id:
            st.session_state.telegram_bot_token = new_bot_token
            st.session_state.telegram_chat_id = new_chat_id
            
            if new_bot_token and new_chat_id:
                try:
                    result = configure_telegram(new_bot_token, new_chat_id)
                    if result['success']:
                        st.success("✅ Telegram connected successfully!")
                        st.session_state.telegram_configured = True
                    else:
                        st.error(f"❌ Telegram connection failed: {result['error']}")
                        st.session_state.telegram_configured = False
                except Exception as e:
                    st.error(f"❌ Error configuring Telegram: {str(e)}")
                    st.session_state.telegram_configured = False
        
        # Test connection button
        if st.session_state.telegram_bot_token and st.session_state.telegram_chat_id:
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🧪 Test Connection"):
                    try:
                        result = st.session_state.telegram_notifier.test_connection()
                        if result['success']:
                            st.success("✅ Test message sent!")
                        else:
                            st.error(f"❌ Test failed: {result['error']}")
                    except Exception as e:
                        st.error(f"❌ Test error: {str(e)}")
            
            with col2:
                st.session_state.telegram_min_spread = st.number_input(
                    "Min Spread %:",
                    min_value=0.1,
                    max_value=10.0,
                    value=st.session_state.telegram_min_spread,
                    step=0.1,
                    format="%.1f",
                    help="Minimum spread percentage for Telegram alerts"
                )
        
        # Instructions
        with st.expander("📋 Setup Instructions"):
            st.markdown("""
            **Step 1: Create a Telegram Bot**
            1. Open Telegram and search for `@BotFather`
            2. Send `/newbot` and follow the instructions
            3. Copy the bot token (looks like: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)
            
            **Step 2: Get Your Chat ID**
            1. Search for `@userinfobot` in Telegram
            2. Send `/start` to get your Chat ID
            3. Copy the number (looks like: `123456789`)
            
            **Step 3: Test Connection**
            1. Enter both values above
            2. Click 'Test Connection'
            3. You should receive a test message!
            """)

# Main content tabs
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📈 Binance P2P", 
    "🔄 OKX P2P", 
    "💹 Spot Comparison", 
    "🌐 Cross-Market", 
    "👀 Followed Offers", 
    "📊 Analytics"
])

with tab1:
    st.header("🎯 Binance P2P Market")
    
    latest_binance = st.session_state.data_manager.get_latest_spreads_by_market('Binance P2P', limit=10)
    
    if latest_binance:
        df_binance = pd.DataFrame([{
            'Time': safe_datetime_format(spread['timestamp']),
            'Buy Price': f"{spread['spread_data']['fiat']} {spread['spread_data']['buy_offer']['price']:.4f}",
            'Sell Price': f"{spread['spread_data']['fiat']} {spread['spread_data']['sell_offer']['price']:.4f}",
            'Spread %': f"{spread['spread_data']['spread_percentage']:.3f}%",
            'Buy Trader': spread['spread_data']['buy_offer']['trader'],
            'Sell Trader': spread['spread_data']['sell_offer']['trader'],
            'Buy Link': spread['spread_data']['buy_offer']['link'],
            'Sell Link': spread['spread_data']['sell_offer']['link']
        } for spread in latest_binance])
        
        st.dataframe(df_binance, use_container_width=True, hide_index=True, column_config={
            'Buy Link': st.column_config.LinkColumn('Buy Link', display_text='🔗 Buy'),
            'Sell Link': st.column_config.LinkColumn('Sell Link', display_text='🔗 Sell')
        })
        
        # Show best current spread
        if latest_binance:
            best = latest_binance[0]['spread_data']
            st.subheader("🏆 Best Current Spread")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Spread Percentage", f"{best['spread_percentage']:.3f}%")
            with col2:
                st.metric("Buy Price", f"{best['fiat']} {best['buy_offer']['price']:.4f}")
            with col3:
                st.metric("Sell Price", f"{best['fiat']} {best['sell_offer']['price']:.4f}")
    else:
        st.info("No Binance P2P data available. Click 'Quick Scan' to start scanning.")

with tab2:
    st.header("🔄 OKX P2P Market")
    
    latest_okx = st.session_state.data_manager.get_latest_spreads_by_market('OKX P2P', limit=10)
    
    if latest_okx:
        df_okx = pd.DataFrame([{
            'Time': safe_datetime_format(spread['timestamp']),
            'Buy Price': f"{spread['spread_data']['fiat']} {spread['spread_data']['buy_offer']['price']:.4f}",
            'Sell Price': f"{spread['spread_data']['fiat']} {spread['spread_data']['sell_offer']['price']:.4f}",
            'Spread %': f"{spread['spread_data']['spread_percentage']:.3f}%",
            'Buy Trader': spread['spread_data']['buy_offer']['trader'],
            'Sell Trader': spread['spread_data']['sell_offer']['trader'],
            'Buy Link': spread['spread_data']['buy_offer']['link'],
            'Sell Link': spread['spread_data']['sell_offer']['link']
        } for spread in latest_okx])
        
        st.dataframe(df_okx, use_container_width=True, hide_index=True, column_config={
            'Buy Link': st.column_config.LinkColumn('Buy Link', display_text='🔗 Buy'),
            'Sell Link': st.column_config.LinkColumn('Sell Link', display_text='🔗 Sell')
        })
        
        # Show best current spread
        if latest_okx:
            best = latest_okx[0]['spread_data']
            st.subheader("🏆 Best Current Spread")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Spread Percentage", f"{best['spread_percentage']:.3f}%")
            with col2:
                st.metric("Buy Price", f"{best['fiat']} {best['buy_offer']['price']:.4f}")
            with col3:
                st.metric("Sell Price", f"{best['fiat']} {best['sell_offer']['price']:.4f}")
    else:
        st.info("No OKX P2P data available. Click 'Quick Scan' to start scanning.")

with tab3:
    st.header("💹 Spot Market Comparison")
    
    # Get latest spot analysis
    spot_analysis = st.session_state.data_manager.get_latest_spot_analysis(limit=10)
    
    if spot_analysis:
        st.subheader("📊 P2P vs Spot Premium/Discount")
        
        for analysis in spot_analysis[:1]:  # Show latest analysis
            data = analysis['analysis_data']
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Spot Price", f"{data['fiat']} {data['spot_price']:.4f}")
            
            with col2:
                if 'binance_premium' in data:
                    premium = data['binance_premium']
                    st.metric("Binance P2P Premium", f"{premium:.3f}%", 
                            delta=f"vs Spot", delta_color="inverse" if premium > 0 else "normal")
            
            with col3:
                if 'okx_premium' in data:
                    premium = data['okx_premium']
                    st.metric("OKX P2P Premium", f"{premium:.3f}%", 
                            delta=f"vs Spot", delta_color="inverse" if premium > 0 else "normal")
        
        # Show arbitrage opportunities
        st.subheader("🎯 Arbitrage Opportunities")
        
        arbitrage_ops = []
        for analysis in spot_analysis:
            data = analysis['analysis_data']
            
            # P2P buy -> Spot sell opportunities
            if 'binance_premium' in data and data['binance_premium'] < -1:  # P2P cheaper than spot
                arbitrage_ops.append({
                    'Time': safe_datetime_format(analysis['timestamp']),
                    'Opportunity': 'Buy Binance P2P → Sell Spot',
                    'Profit %': f"{abs(data['binance_premium']):.3f}%",
                    'P2P Price': f"{data['fiat']} {data.get('binance_p2p_price', 0):.4f}",
                    'Spot Price': f"{data['fiat']} {data['spot_price']:.4f}"
                })
            
            if 'okx_premium' in data and data['okx_premium'] < -1:  # P2P cheaper than spot
                arbitrage_ops.append({
                    'Time': safe_datetime_format(analysis['timestamp']),
                    'Opportunity': 'Buy OKX P2P → Sell Spot',
                    'Profit %': f"{abs(data['okx_premium']):.3f}%",
                    'P2P Price': f"{data['fiat']} {data.get('okx_p2p_price', 0):.4f}",
                    'Spot Price': f"{data['fiat']} {data['spot_price']:.4f}"
                })
        
        if arbitrage_ops:
            df_arbitrage = pd.DataFrame(arbitrage_ops)
            st.dataframe(df_arbitrage, width='stretch', hide_index=True)
        else:
            st.info("No arbitrage opportunities detected. Opportunities appear when P2P prices are significantly different from spot prices.")
            
    else:
        st.info("No spot analysis data available. Click 'Spot Analysis' to start analyzing.")

with tab4:
    st.header("🌐 Cross-Market Analysis")
    
    # Compare latest spreads from both markets
    latest_binance = st.session_state.data_manager.get_latest_spreads_by_market('Binance P2P', limit=1)
    latest_okx = st.session_state.data_manager.get_latest_spreads_by_market('OKX P2P', limit=1)
    
    if latest_binance and latest_okx:
        binance_data = latest_binance[0]['spread_data']
        okx_data = latest_okx[0]['spread_data']
        
        # Cross-market comparison
        st.subheader("📊 Market Comparison")
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Binance Best Spread", f"{binance_data['spread_percentage']:.3f}%")
        with col2:
            st.metric("OKX Best Spread", f"{okx_data['spread_percentage']:.3f}%")
        
        # Cross-exchange arbitrage opportunities
        st.subheader("🔄 Cross-Exchange Arbitrage")
        
        cross_opportunities = st.session_state.market_analyzer.find_cross_exchange_opportunities(
            binance_data, okx_data
        )
        
        if cross_opportunities:
            for opp in cross_opportunities:
                st.success(f"💰 {opp['description']}")
                st.info(f"Estimated profit: {opp['profit_percentage']:.3f}%")
        else:
            st.info("No cross-exchange arbitrage opportunities detected at current prices.")
        
        # Price comparison chart
        st.subheader("📈 Price Comparison Chart")
        
        # Get historical data for chart
        binance_history = st.session_state.data_manager.get_latest_spreads_by_market('Binance P2P', limit=20)
        okx_history = st.session_state.data_manager.get_latest_spreads_by_market('OKX P2P', limit=20)
        
        if binance_history and okx_history:
            chart_data = []
            
            for spread in binance_history:
                chart_data.append({
                    'Time': spread['timestamp'],
                    'Market': 'Binance P2P',
                    'Spread %': spread['spread_data']['spread_percentage'],
                    'Buy Price': spread['spread_data']['buy_offer']['price'],
                    'Sell Price': spread['spread_data']['sell_offer']['price']
                })
            
            for spread in okx_history:
                chart_data.append({
                    'Time': spread['timestamp'],
                    'Market': 'OKX P2P', 
                    'Spread %': spread['spread_data']['spread_percentage'],
                    'Buy Price': spread['spread_data']['buy_offer']['price'],
                    'Sell Price': spread['spread_data']['sell_offer']['price']
                })
            
            df_chart = pd.DataFrame(chart_data)
            
            fig = px.line(df_chart, x='Time', y='Spread %', color='Market',
                         title='Spread Comparison Across Markets')
            st.plotly_chart(fig, width='stretch')
    else:
        st.info("Need data from both Binance and OKX markets for cross-market analysis. Click 'Quick Scan' to gather data.")

with tab5:
    st.header("👀 Followed Offers")
    
    followed_offers = st.session_state.data_manager.get_followed_offers()
    
    if followed_offers:
        # Filter controls
        col1, col2 = st.columns(2)
        with col1:
            status_filter = st.selectbox("Filter by Status:", ["All", "Active", "Inactive"])
        with col2:
            market_filter = st.selectbox("Filter by Market:", ["All", "Binance P2P", "OKX P2P"])
        
        # Apply filters
        filtered_offers = followed_offers
        if status_filter != "All":
            filtered_offers = [o for o in filtered_offers if o['status'] == status_filter]
        
        # Display followed offers
        if filtered_offers:
            for offer in filtered_offers:
                with st.expander(f"Offer {offer['id']} - {offer['trader']} ({offer['status']})"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.write(f"**Price:** {offer['fiat']} {offer['price']:.4f}")
                        st.write(f"**Amount:** {offer['amount']}")
                    with col2:
                        st.write(f"**Completion Rate:** {offer['completion_rate']:.1f}%")
                        st.write(f"**Orders:** {offer['orders_count']}")
                    with col3:
                        st.write(f"**Added:** {safe_datetime_format(offer['added_time'])}")
                        st.write(f"**Last Seen:** {safe_datetime_format(offer['last_seen'])}")
                    
                    if st.button(f"Remove from followed", key=f"remove_{offer['id']}"):
                        st.session_state.data_manager.remove_followed_offer(offer['id'])
                        st.success(f"Removed offer {offer['id']}")
                        st.rerun()
        else:
            st.info("No followed offers match the current filters.")
    else:
        st.info("No offers are currently being followed. Add offers from the market tabs to track them.")

with tab6:
    st.header("📊 Analytics & Statistics")
    
    # Overall statistics
    data_stats = st.session_state.data_manager.get_statistics()
    
    if data_stats:
        st.subheader("📈 Overall Statistics")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Spreads Recorded", data_stats['spreads']['total'])
        with col2:
            st.metric("Binance P2P Spreads", data_stats['spreads'].get('Binance P2P', 0))
        with col3:
            st.metric("OKX P2P Spreads", data_stats['spreads'].get('OKX P2P', 0))
        with col4:
            st.metric("Followed Offers", f"{data_stats['followed_offers']['active']}/{data_stats['followed_offers']['total']}")
    
    # Recent alerts
    if st.session_state.alert_history:
        st.subheader("🚨 Recent Alerts")
        recent_alerts = st.session_state.alert_history[:5]
        
        for alert in recent_alerts:
            alert_time = alert['timestamp'].strftime('%H:%M:%S')
            market = alert.get('market', 'Unknown')
            st.info(f"**{alert_time}** - {market}: {alert['spread_percentage']:.3f}% spread detected")
    
    # Performance charts
    st.subheader("📊 Performance Charts")
    
    # Get recent data for charts
    recent_spreads = st.session_state.data_manager.get_recent_spreads_all_markets(hours=24)
    
    if recent_spreads:
        # Spread percentage over time
        chart_data = []
        for spread in recent_spreads:
            chart_data.append({
                'Time': spread['timestamp'],
                'Spread %': spread['spread_data']['spread_percentage'],
                'Market': spread['spread_data'].get('market', 'Unknown')
            })
        
        df_performance = pd.DataFrame(chart_data)
        
        if not df_performance.empty:
            fig = px.scatter(df_performance, x='Time', y='Spread %', color='Market',
                           title='Spread Performance Over Time (24h)')
            st.plotly_chart(fig, width='stretch')
            
            # Best spreads summary
            st.subheader("🏆 Best Spreads (24h)")
            best_spreads = df_performance.nlargest(5, 'Spread %')
            st.dataframe(best_spreads, use_container_width=True, hide_index=True)
    else:
        st.info("No recent data available for analytics. Start scanning to generate analytics data.")

# Auto-refresh for real-time updates
time.sleep(1)
