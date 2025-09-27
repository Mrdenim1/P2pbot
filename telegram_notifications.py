"""
Telegram Bot Integration for P2P Arbitrage Alerts
Sends notifications for profitable arbitrage opportunities
"""

import requests
import json
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging


class TelegramNotifier:
    """Handles Telegram bot notifications for arbitrage alerts"""
    
    def __init__(self, bot_token: Optional[str] = None, chat_id: Optional[str] = None):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{bot_token}" if bot_token else None
        self.enabled = bool(bot_token and chat_id)
        
        # Rate limiting
        self.last_alert_time = {}
        self.min_interval = 300  # 5 minutes between similar alerts
        
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def set_credentials(self, bot_token: str, chat_id: str):
        """Update Telegram credentials"""
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{bot_token}"
        self.enabled = True
        
    def test_connection(self) -> Dict[str, Any]:
        """Test if Telegram bot is configured correctly"""
        if not self.enabled:
            return {
                'success': False,
                'error': 'Bot token or chat ID not configured'
            }
        
        try:
            # Test bot info
            response = requests.get(f"{self.base_url}/getMe", timeout=10)
            if response.status_code == 200:
                bot_info = response.json()
                
                # Test sending message
                test_message = "🤖 Bot connected successfully! Ready for arbitrage alerts."
                send_result = self._send_message(test_message)
                
                return {
                    'success': True,
                    'bot_info': bot_info.get('result', {}),
                    'message_sent': send_result['success']
                }
            else:
                return {
                    'success': False,
                    'error': f'Bot API error: {response.status_code}'
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': f'Connection failed: {str(e)}'
            }
    
    def _send_message(self, message: str, parse_mode: str = 'HTML') -> Dict[str, Any]:
        """Send a message to Telegram chat"""
        if not self.enabled:
            return {'success': False, 'error': 'Telegram not configured'}
        
        try:
            payload = {
                'chat_id': self.chat_id,
                'text': message,
                'parse_mode': parse_mode,
                'disable_web_page_preview': True
            }
            
            response = requests.post(
                f"{self.base_url}/sendMessage",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                return {'success': True, 'response': response.json()}
            else:
                error_msg = f"Telegram API error: {response.status_code} - {response.text}"
                self.logger.error(error_msg)
                return {'success': False, 'error': error_msg}
                
        except Exception as e:
            error_msg = f"Failed to send Telegram message: {str(e)}"
            self.logger.error(error_msg)
            return {'success': False, 'error': error_msg}
    
    def _should_send_alert(self, alert_key: str) -> bool:
        """Check if enough time has passed since last similar alert"""
        now = datetime.now().timestamp()
        last_time = self.last_alert_time.get(alert_key, 0)
        
        if now - last_time >= self.min_interval:
            self.last_alert_time[alert_key] = now
            return True
        return False
    
    def send_arbitrage_alert(
        self,
        spread_data: Dict,
        market_type: str = "P2P",
        min_spread_threshold: float = 0.5
    ) -> Dict[str, Any]:
        """Send arbitrage opportunity alert"""
        if not self.enabled:
            return {'success': False, 'error': 'Telegram not configured'}
        
        try:
            spread = spread_data.get('spread_percentage', 0)
            
            # Check if spread meets minimum threshold
            if abs(spread) < min_spread_threshold:
                return {'success': False, 'error': 'Spread below threshold'}
            
            # Create unique alert key for rate limiting
            asset = spread_data.get('asset', 'UNKNOWN')
            fiat = spread_data.get('fiat', 'UNKNOWN')
            alert_key = f"{market_type}_{asset}_{fiat}_{int(spread)}"
            
            if not self._should_send_alert(alert_key):
                return {'success': False, 'error': 'Rate limited - too soon since last alert'}
            
            # Format alert message
            message = self._format_arbitrage_message(spread_data, market_type)
            
            return self._send_message(message)
            
        except Exception as e:
            error_msg = f"Error sending arbitrage alert: {str(e)}"
            self.logger.error(error_msg)
            return {'success': False, 'error': error_msg}
    
    def _format_arbitrage_message(self, data: Dict, market_type: str) -> str:
        """Format arbitrage alert message for Telegram"""
        try:
            asset = data.get('asset', 'UNKNOWN')
            fiat = data.get('fiat', 'UNKNOWN')
            spread = data.get('spread_percentage', 0)
            buy_price = data.get('buy_price', 0)
            sell_price = data.get('sell_price', 0)
            buy_platform = data.get('buy_platform', 'Unknown')
            sell_platform = data.get('sell_platform', 'Unknown')
            
            # Determine alert type
            if spread > 0:
                alert_emoji = "🚀"
                alert_type = "ARBITRAGE OPPORTUNITY"
            else:
                alert_emoji = "⚠️"
                alert_type = "REVERSE SPREAD"
            
            message = f"""
{alert_emoji} <b>{alert_type}</b> {alert_emoji}

💰 <b>Asset:</b> {asset}/{fiat}
📊 <b>Market:</b> {market_type}
📈 <b>Spread:</b> {spread:.2f}%

🔹 <b>Buy from:</b> {buy_platform}
💸 <b>Price:</b> {buy_price:.4f} {fiat}

🔸 <b>Sell to:</b> {sell_platform} 
💰 <b>Price:</b> {sell_price:.4f} {fiat}

⏰ <b>Time:</b> {datetime.now().strftime('%H:%M:%S')}

<i>⚡ Act fast! Prices change quickly in P2P markets</i>
            """.strip()
            
            return message
            
        except Exception as e:
            self.logger.error(f"Error formatting message: {str(e)}")
            return f"❌ Error formatting arbitrage alert for {data.get('asset', 'UNKNOWN')}"
    
    def send_cross_market_alert(
        self,
        cross_market_data: Dict,
        min_spread_threshold: float = 1.0
    ) -> Dict[str, Any]:
        """Send cross-market arbitrage alert (P2P vs Spot)"""
        if not self.enabled:
            return {'success': False, 'error': 'Telegram not configured'}
        
        try:
            spread = cross_market_data.get('spread_percentage', 0)
            
            if abs(spread) < min_spread_threshold:
                return {'success': False, 'error': 'Cross-market spread below threshold'}
            
            # Rate limiting
            asset = cross_market_data.get('asset', 'UNKNOWN')
            alert_key = f"CROSS_{asset}_{int(spread)}"
            
            if not self._should_send_alert(alert_key):
                return {'success': False, 'error': 'Rate limited'}
            
            message = self._format_cross_market_message(cross_market_data)
            return self._send_message(message)
            
        except Exception as e:
            error_msg = f"Error sending cross-market alert: {str(e)}"
            self.logger.error(error_msg)
            return {'success': False, 'error': error_msg}
    
    def _format_cross_market_message(self, data: Dict) -> str:
        """Format cross-market alert message"""
        try:
            asset = data.get('asset', 'UNKNOWN')
            spread = data.get('spread_percentage', 0)
            p2p_price = data.get('p2p_price', 0)
            spot_price = data.get('spot_price', 0)
            
            alert_emoji = "🌐" if spread > 0 else "⚠️"
            
            message = f"""
{alert_emoji} <b>CROSS-MARKET OPPORTUNITY</b> {alert_emoji}

💎 <b>Asset:</b> {asset}
📊 <b>Spread:</b> {spread:.2f}%

🔹 <b>P2P Market:</b> {p2p_price:.4f}
🔸 <b>Spot Market:</b> {spot_price:.4f}

💡 <b>Strategy:</b> {'Buy Spot → Sell P2P' if spread > 0 else 'Buy P2P → Sell Spot'}

⏰ <b>Time:</b> {datetime.now().strftime('%H:%M:%S')}

<i>🌐 Cross-market arbitrage requires different strategies</i>
            """.strip()
            
            return message
            
        except Exception as e:
            self.logger.error(f"Error formatting cross-market message: {str(e)}")
            return f"❌ Error formatting cross-market alert for {data.get('asset', 'UNKNOWN')}"
    
    def send_daily_summary(self, summary_data: Dict) -> Dict[str, Any]:
        """Send daily summary of opportunities found"""
        if not self.enabled:
            return {'success': False, 'error': 'Telegram not configured'}
        
        try:
            message = f"""
📊 <b>DAILY ARBITRAGE SUMMARY</b> 📊

📅 <b>Date:</b> {datetime.now().strftime('%Y-%m-%d')}

🔥 <b>Total Opportunities:</b> {summary_data.get('total_opportunities', 0)}
💰 <b>Best Spread:</b> {summary_data.get('best_spread', 0):.2f}%
🏆 <b>Top Asset:</b> {summary_data.get('top_asset', 'N/A')}

📈 <b>Market Breakdown:</b>
• Binance P2P: {summary_data.get('binance_count', 0)} opportunities
• OKX P2P: {summary_data.get('okx_count', 0)} opportunities
• Cross-Market: {summary_data.get('cross_market_count', 0)} opportunities

⚡ <b>Average Spread:</b> {summary_data.get('avg_spread', 0):.2f}%

<i>📱 Stay tuned for more opportunities tomorrow!</i>
            """.strip()
            
            return self._send_message(message)
            
        except Exception as e:
            error_msg = f"Error sending daily summary: {str(e)}"
            self.logger.error(error_msg)
            return {'success': False, 'error': error_msg}


# Global notifier instance
telegram_notifier = TelegramNotifier()


def get_telegram_notifier() -> TelegramNotifier:
    """Get the global Telegram notifier instance"""
    return telegram_notifier


def configure_telegram(bot_token: str, chat_id: str) -> Dict[str, Any]:
    """Configure Telegram notifications"""
    notifier = get_telegram_notifier()
    notifier.set_credentials(bot_token, chat_id)
    return notifier.test_connection()