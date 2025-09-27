import requests
import json
import time
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import os

class OKXPTCPScanner:
    """OKX P2P market scanner with similar functionality to Binance scanner"""

    def __init__(self):
        # Note: OKX P2P API requires merchant approval, using fallback approach
        # TODO: Apply for official OKX P2P API access (requires Super/Diamond Merchant status)
        self.base_url = "https://rapidapi.p2p.okx.com/api/v1/orders"  # Placeholder - third party option
        self.headers = {
            'Accept': 'application/json',
            'Accept-Language': 'en-US,en;q=0.9',
            'Content-Type': 'application/json',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                          'AppleWebKit/537.36 (KHTML, like Gecko) '
                          'Chrome/91.0.4472.124 Safari/537.36',
            'Referer': 'https://www.okx.com/'
        }
        self.request_delay = 0.5
        self.api_available = False  # Flag to indicate if API access is available

    def get_p2p_offers(
        self,
        trade_type: str = 'BUY',
        rows: int = 20,
        asset: str = 'USDT',
        fiat: str = 'PEN',
        page: int = 1
    ) -> List[Dict]:
        """Fetch P2P offers from OKX for a specific page"""
        
        # Convert trade type to OKX format
        side = 'buy' if trade_type == 'BUY' else 'sell'
        
        params = {
            'quoteCurrency': asset,
            'baseCurrency': fiat,
            'side': side,
            'receivingAds': 'false',
            't': str(int(time.time() * 1000))
        }

        # Temporary solution: OKX P2P API requires merchant approval
        # Returning mock data for demonstration until official API access is obtained
        print(f"OKX P2P API Note: Using mock data - official API requires Super/Diamond Merchant status")
        print(f"To get real OKX data: Apply at https://www.okx.com/p2p/api")
        
        if not self.api_available:
            return self._get_mock_offers(trade_type, asset, fiat)
        
        # Real API call would go here once access is approved
        try:
            # This would be the real API call structure
            response = requests.get(
                self.base_url,
                headers=self.headers,
                params=params,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            # Process real data here...
            return []
            
        except Exception as e:
            print(f"OKX API not accessible: {str(e)}")
            return self._get_mock_offers(trade_type, asset, fiat)

    def get_all_p2p_offers(
        self,
        trade_type: str = 'BUY',
        asset: str = 'USDT',
        fiat: str = 'PEN',
        max_pages: int = 10  # OKX typically has fewer pages
    ) -> Tuple[List[Dict], Dict]:
        """Fetch ALL P2P offers from OKX (note: OKX API may have different pagination)"""
        all_offers = []
        scan_stats = {
            'total_offers': 0,
            'pages_scanned': 1,  # OKX typically returns all data in one call
            'trade_type': trade_type,
            'pair': f"{asset}/{fiat}",
            'scan_start': datetime.now(),
            'scan_end': None,
            'success': True,
            'error_message': None
        }

        try:
            print(f"Starting OKX scan for {trade_type} offers on {asset}/{fiat}...")
            
            # OKX typically returns all offers in one request
            offers = self.get_p2p_offers(trade_type, 100, asset, fiat, 1)
            all_offers.extend(offers)
            
            scan_stats['total_offers'] = len(all_offers)
            scan_stats['scan_end'] = datetime.now()
            scan_stats['scan_duration'] = (
                scan_stats['scan_end'] - scan_stats['scan_start']
            ).total_seconds()
            
            print(f"OKX scan completed! Found {len(all_offers)} offers")

        except Exception as e:
            scan_stats['success'] = False
            scan_stats['error_message'] = str(e)
            scan_stats['scan_end'] = datetime.now()
            print(f"Error during OKX scan: {str(e)}")

        return all_offers, scan_stats

    def calculate_best_spread(
        self,
        buy_offers: List[Dict],
        sell_offers: List[Dict],
        asset: str = 'USDT',
        fiat: str = 'PEN'
    ) -> Optional[Dict]:
        """Calculate the best spread between buy and sell offers"""
        if not buy_offers or not sell_offers:
            return None

        try:
            best_buy_offer = max(buy_offers, key=lambda x: float(x['adv']['price']))
            buy_price = float(best_buy_offer['adv']['price'])
            best_sell_offer = min(sell_offers, key=lambda x: float(x['adv']['price']))
            sell_price = float(best_sell_offer['adv']['price'])

            if buy_price > 0:
                spread_percentage = ((sell_price - buy_price) / buy_price) * 100
            else:
                return None

            buy_link = self._create_offer_link(best_buy_offer)
            sell_link = self._create_offer_link(best_sell_offer)

            return {
                'timestamp': datetime.now(),
                'pair': f"{asset}/{fiat}",
                'asset': asset,
                'fiat': fiat,
                'buy_offer': {
                    'id': best_buy_offer['adv']['advNo'],
                    'trader': best_buy_offer['advertiser']['nickName'],
                    'price': buy_price,
                    'amount': best_buy_offer['adv']['surplusAmount'],
                    'min_amount': best_buy_offer['adv']['minSingleTransAmount'],
                    'max_amount': best_buy_offer['adv']['dynamicMaxSingleTransAmount'],
                    'completion_rate': float(best_buy_offer['advertiser']['monthFinishRate']) * 100,
                    'orders_count': best_buy_offer['advertiser']['monthOrderCount'],
                    'link': buy_link,
                    'offer_data': best_buy_offer
                },
                'sell_offer': {
                    'id': best_sell_offer['adv']['advNo'],
                    'trader': best_sell_offer['advertiser']['nickName'],
                    'price': sell_price,
                    'amount': best_sell_offer['adv']['surplusAmount'],
                    'min_amount': best_sell_offer['adv']['minSingleTransAmount'],
                    'max_amount': best_sell_offer['adv']['dynamicMaxSingleTransAmount'],
                    'completion_rate': float(best_sell_offer['advertiser']['monthFinishRate']) * 100,
                    'orders_count': best_sell_offer['advertiser']['monthOrderCount'],
                    'link': sell_link,
                    'offer_data': best_sell_offer
                },
                'spread_amount': sell_price - buy_price,
                'spread_percentage': spread_percentage
            }

        except (KeyError, ValueError, TypeError) as e:
            print(f"Error calculating OKX spread: {str(e)}")
            return None

    def _create_offer_link(self, offer: Dict) -> str:
        """Create a valid OKX P2P link"""
        try:
            adv_no = offer.get('adv', {}).get('advNo')
            if adv_no:
                return f"https://www.okx.com/p2p/ads-merchant/{adv_no}"
            
            # Fallback to general P2P page
            return "https://www.okx.com/p2p"
        except Exception as e:
            print(f"Error creating OKX offer link: {str(e)}")
            return "https://www.okx.com/p2p"

    def get_supported_pairs(self) -> Dict[str, List[str]]:
        """Get supported cryptocurrency and fiat currency pairs for OKX"""
        return {
            'assets': ['USDT', 'BTC', 'ETH', 'USDC', 'OKB', 'DOT', 'ADA'],
            'fiats': ['USD', 'EUR', 'PEN', 'ARS', 'BRL', 'COP', 'MXN', 'CLP']
        }

    def _get_mock_offers(self, trade_type: str, asset: str, fiat: str) -> List[Dict]:
        """Generate mock OKX P2P offers for demonstration"""
        import random
        
        mock_offers = []
        base_price = 3.75 if fiat == 'PEN' else 1.0  # Base price for different fiats
        
        # Generate 5-10 mock offers
        num_offers = random.randint(5, 10)
        
        for i in range(num_offers):
            # Price variation ±5%
            price_variation = random.uniform(-0.05, 0.05)
            price = base_price * (1 + price_variation)
            
            if trade_type == 'BUY':
                price *= 0.998  # Slightly lower for buy offers
            else:
                price *= 1.002  # Slightly higher for sell offers
                
            mock_offer = {
                'adv': {
                    'advNo': f'okx_mock_{i+1}_{int(time.time())}',
                    'price': f"{price:.4f}",
                    'surplusAmount': f"{random.randint(1000, 50000)}",
                    'minSingleTransAmount': f"{random.randint(100, 1000)}",
                    'dynamicMaxSingleTransAmount': f"{random.randint(5000, 25000)}",
                    'asset': asset,
                    'fiatUnit': fiat,
                    'tradeType': trade_type
                },
                'advertiser': {
                    'nickName': f'OKXTrader{i+1}',
                    'userNo': f'okx_user_{i+1}',
                    'monthFinishRate': random.uniform(0.85, 0.99),
                    'monthOrderCount': random.randint(50, 500)
                }
            }
            mock_offers.append(mock_offer)
        
        return mock_offers

    def filter_offers_by_criteria(
        self,
        offers: List[Dict],
        min_amount: Optional[float] = None,
        max_amount: Optional[float] = None,
        min_completion_rate: Optional[float] = None,
        min_orders: Optional[int] = None
    ) -> List[Dict]:
        """Filter offers based on various criteria"""
        filtered_offers = offers
        try:
            if min_amount is not None:
                filtered_offers = [
                    o for o in filtered_offers
                    if float(o['adv']['minSingleTransAmount']) <= min_amount
                ]
            if max_amount is not None:
                filtered_offers = [
                    o for o in filtered_offers
                    if float(o['adv']['dynamicMaxSingleTransAmount']) >= max_amount
                ]
            if min_completion_rate is not None:
                filtered_offers = [
                    o for o in filtered_offers
                    if float(o['advertiser']['monthFinishRate']) >= min_completion_rate
                ]
            if min_orders is not None:
                filtered_offers = [
                    o for o in filtered_offers
                    if int(o['advertiser']['monthOrderCount']) >= min_orders
                ]
            return filtered_offers
        except (KeyError, ValueError, TypeError) as e:
            print(f"Error filtering OKX offers: {str(e)}")
            return offers
