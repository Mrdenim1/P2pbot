import requests
import json
import time
from datetime import datetime
from typing import List, Dict, Optional, Tuple

class BinanceP2PScanner:
    """Enhanced scanner for Binance P2P market with complete pagination support"""

    def __init__(self):
        self.base_url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"
        self.headers = {
            'Accept': '*/*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Content-Type': 'application/json',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                          'AppleWebKit/537.36 (KHTML, like Gecko) '
                          'Chrome/91.0.4472.124 Safari/537.36'
        }
        self.request_delay = 0.5  # Delay between requests to avoid rate limiting

    def get_p2p_offers(
        self,
        trade_type: str = 'BUY',
        rows: int = 20,
        asset: str = 'USDT',
        fiat: str = 'PEN',
        page: int = 1
    ) -> List[Dict]:
        """Fetch P2P offers from Binance for a specific page"""
        payload = {
            "asset": asset,
            "fiat": fiat,
            "merchantCheck": False,
            "page": page,
            "payTypes": [],
            "publisherType": None,
            "rows": min(rows, 20),
            "tradeType": trade_type
        }

        try:
            response = requests.post(
                self.base_url,
                headers=self.headers,
                json=payload,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()

            if data.get('success') and data.get('data'):
                return data['data']
            else:
                print(f"API Error: {data.get('message', 'Unknown error')}")
                return []

        except requests.exceptions.RequestException as e:
            print(f"Request error: {str(e)}")
            return []
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {str(e)}")
            return []
        except Exception as e:
            print(f"Unexpected error: {str(e)}")
            return []

    def get_all_p2p_offers(
        self,
        trade_type: str = 'BUY',
        asset: str = 'USDT',
        fiat: str = 'PEN',
        max_pages: int = 50
    ) -> Tuple[List[Dict], Dict]:
        """Fetch ALL P2P offers by iterating through all available pages"""
        all_offers = []
        page = 1
        total_pages_scanned = 0
        empty_pages_count = 0

        scan_stats = {
            'total_offers': 0,
            'pages_scanned': 0,
            'trade_type': trade_type,
            'pair': f"{asset}/{fiat}",
            'scan_start': datetime.now(),
            'scan_end': None,
            'success': True,
            'error_message': None
        }

        try:
            print(f"Starting complete scan for {trade_type} offers on {asset}/{fiat}...")

            while page <= max_pages:
                print(f"Scanning page {page}...")
                page_offers = self.get_p2p_offers(trade_type, 20, asset, fiat, page)
                total_pages_scanned += 1

                if not page_offers:
                    empty_pages_count += 1
                    print(f"Page {page} is empty")
                    if empty_pages_count >= 3:
                        print("Found 3 consecutive empty pages, stopping scan")
                        break
                else:
                    empty_pages_count = 0
                    all_offers.extend(page_offers)
                    print(f"Found {len(page_offers)} offers on page {page}")

                time.sleep(self.request_delay)
                page += 1

            scan_stats['total_offers'] = len(all_offers)
            scan_stats['pages_scanned'] = total_pages_scanned
            scan_stats['scan_end'] = datetime.now()
            scan_stats['scan_duration'] = (
                scan_stats['scan_end'] - scan_stats['scan_start']
            ).total_seconds()
            print(f"Scan completed! Found {len(all_offers)} offers across {total_pages_scanned} pages")

        except Exception as e:
            scan_stats['success'] = False
            scan_stats['error_message'] = str(e)
            scan_stats['scan_end'] = datetime.now()
            print(f"Error during complete scan: {str(e)}")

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
            print(f"Error calculating spread: {str(e)}")
            return None

    def find_all_spreads(
        self,
        asset: str = 'USDT',
        fiat: str = 'PEN',
        max_pages: int = 50
    ) -> Tuple[List[Dict], Dict]:
        """Find all possible spreads by scanning all buy and sell offers"""
        print(f"Starting complete spread analysis for {asset}/{fiat}...")
        buy_offers, buy_stats = self.get_all_p2p_offers('BUY', asset, fiat, max_pages)
        sell_offers, sell_stats = self.get_all_p2p_offers('SELL', asset, fiat, max_pages)
        all_spreads = []

        if buy_offers and sell_offers:
            buy_offers_sorted = sorted(buy_offers, key=lambda x: float(x['adv']['price']), reverse=True)
            sell_offers_sorted = sorted(sell_offers, key=lambda x: float(x['adv']['price']))

            for buy_offer in buy_offers_sorted[:10]:
                for sell_offer in sell_offers_sorted[:10]:
                    try:
                        buy_price = float(buy_offer['adv']['price'])
                        sell_price = float(sell_offer['adv']['price'])
                        if buy_price > 0:
                            spread_percentage = ((sell_price - buy_price) / buy_price) * 100
                            spread_data = {
                                'timestamp': datetime.now(),
                                'pair': f"{asset}/{fiat}",
                                'asset': asset,
                                'fiat': fiat,
                                'buy_offer': {
                                    'id': buy_offer['adv']['advNo'],
                                    'trader': buy_offer['advertiser']['nickName'],
                                    'price': buy_price,
                                    'amount': buy_offer['adv']['surplusAmount'],
                                    'completion_rate': float(buy_offer['advertiser']['monthFinishRate']) * 100,
                                    'link': self._create_offer_link(buy_offer),
                                    'offer_data': buy_offer
                                },
                                'sell_offer': {
                                    'id': sell_offer['adv']['advNo'],
                                    'trader': sell_offer['advertiser']['nickName'],
                                    'price': sell_price,
                                    'amount': sell_offer['adv']['surplusAmount'],
                                    'completion_rate': float(sell_offer['advertiser']['monthFinishRate']) * 100,
                                    'link': self._create_offer_link(sell_offer),
                                    'offer_data': sell_offer
                                },
                                'spread_amount': sell_price - buy_price,
                                'spread_percentage': spread_percentage,
                                'rank': len(all_spreads) + 1
                            }
                            all_spreads.append(spread_data)
                    except (KeyError, ValueError, TypeError):
                        continue

            all_spreads.sort(key=lambda x: x['spread_percentage'], reverse=True)

        combined_stats = {
            'total_buy_offers': len(buy_offers),
            'total_sell_offers': len(sell_offers),
            'total_spreads_calculated': len(all_spreads),
            'buy_pages_scanned': buy_stats['pages_scanned'],
            'sell_pages_scanned': sell_stats['pages_scanned'],
            'total_pages_scanned': buy_stats['pages_scanned'] + sell_stats['pages_scanned'],
            'pair': f"{asset}/{fiat}",
            'scan_start': min(buy_stats['scan_start'], sell_stats['scan_start']),
            'scan_end': max(buy_stats['scan_end'] or datetime.now(), sell_stats['scan_end'] or datetime.now()),
            'buy_scan_success': buy_stats['success'],
            'sell_scan_success': sell_stats['success'],
            'overall_success': buy_stats['success'] and sell_stats['success']
        }
        combined_stats['total_scan_duration'] = (
            combined_stats['scan_end'] - combined_stats['scan_start']
        ).total_seconds()

        print(f"Complete analysis finished! Found {len(all_spreads)} spread opportunities")
        return all_spreads, combined_stats

    def _create_offer_link(self, offer: Dict) -> str:
        """Create a valid Binance P2P link"""
        try:
            advertiser_no = (
                offer.get('advertiser', {}).get('userNo')
                or offer.get('advertiser', {}).get('advertiserNo')
            )
            if advertiser_no:
                return f"https://c2c.binance.com/es/advertiserDetail?advertiserNo={advertiser_no}"

            adv_no = offer.get('adv', {}).get('advNo') or offer.get('advNo')
            if adv_no:
                asset = offer.get('adv', {}).get('asset', 'USDT')
                fiat = offer.get('adv', {}).get('fiatUnit', 'PEN')
                trade_type = offer.get('adv', {}).get('tradeType', 'SELL').upper()
                return f"https://p2p.binance.com/es/trade/{asset}?fiat={fiat}&tradeType={trade_type}&adNumber={adv_no}"

            return "https://c2c.binance.com/es"
        except Exception as e:
            print(f"Error creating offer link: {str(e)}")
            return "https://c2c.binance.com/es"

    def get_supported_pairs(self) -> Dict[str, List[str]]:
        """Get supported cryptocurrency and fiat currency pairs"""
        return {
            'assets': ['USDT', 'BTC', 'ETH', 'BNB', 'BUSD', 'ADA', 'DOT', 'MATIC'],
            'fiats': ['PEN', 'USD', 'EUR', 'ARS', 'BRL', 'COP', 'MXN', 'VES', 'CLP', 'UYU']
        }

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
            print(f"Error filtering offers: {str(e)}")
            return offers
