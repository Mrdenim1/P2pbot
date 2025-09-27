from datetime import datetime
from typing import List, Dict, Optional

class MarketAnalyzer:
    """Market analysis tools for cross-market and spot arbitrage detection"""

    def __init__(self):
        pass

    def analyze_spot_premium(self, 
                           spot_price: float, 
                           binance_p2p_data: List[Dict], 
                           okx_p2p_data: List[Dict],
                           asset: str,
                           fiat: str) -> Optional[Dict]:
        """Analyze premium/discount of P2P markets vs spot price"""
        try:
            analysis = {
                'timestamp': datetime.now(),
                'asset': asset,
                'fiat': fiat,
                'spot_price': spot_price,
                'analysis_type': 'spot_premium'
            }

            # Analyze Binance P2P vs Spot
            if binance_p2p_data:
                latest_binance = binance_p2p_data[0]['spread_data']
                binance_avg_price = (latest_binance['buy_offer']['price'] + latest_binance['sell_offer']['price']) / 2
                binance_premium = ((binance_avg_price - spot_price) / spot_price) * 100
                
                analysis['binance_p2p_price'] = binance_avg_price
                analysis['binance_premium'] = binance_premium
                analysis['binance_buy_price'] = latest_binance['buy_offer']['price']
                analysis['binance_sell_price'] = latest_binance['sell_offer']['price']

            # Analyze OKX P2P vs Spot
            if okx_p2p_data:
                latest_okx = okx_p2p_data[0]['spread_data']
                okx_avg_price = (latest_okx['buy_offer']['price'] + latest_okx['sell_offer']['price']) / 2
                okx_premium = ((okx_avg_price - spot_price) / spot_price) * 100
                
                analysis['okx_p2p_price'] = okx_avg_price
                analysis['okx_premium'] = okx_premium
                analysis['okx_buy_price'] = latest_okx['buy_offer']['price']
                analysis['okx_sell_price'] = latest_okx['sell_offer']['price']

            # Detect arbitrage opportunities
            opportunities = []
            
            # P2P buy -> Spot sell opportunities
            if 'binance_premium' in analysis and analysis['binance_premium'] < -1:
                opportunities.append({
                    'type': 'p2p_to_spot',
                    'market': 'Binance P2P',
                    'action': 'Buy P2P, Sell Spot',
                    'profit_percentage': abs(analysis['binance_premium']),
                    'p2p_price': analysis['binance_buy_price'],
                    'spot_price': spot_price
                })

            if 'okx_premium' in analysis and analysis['okx_premium'] < -1:
                opportunities.append({
                    'type': 'p2p_to_spot',
                    'market': 'OKX P2P',
                    'action': 'Buy P2P, Sell Spot',
                    'profit_percentage': abs(analysis['okx_premium']),
                    'p2p_price': analysis['okx_buy_price'],
                    'spot_price': spot_price
                })

            # Spot buy -> P2P sell opportunities
            if 'binance_premium' in analysis and analysis['binance_premium'] > 1:
                opportunities.append({
                    'type': 'spot_to_p2p',
                    'market': 'Binance P2P',
                    'action': 'Buy Spot, Sell P2P',
                    'profit_percentage': analysis['binance_premium'],
                    'spot_price': spot_price,
                    'p2p_price': analysis['binance_sell_price']
                })

            if 'okx_premium' in analysis and analysis['okx_premium'] > 1:
                opportunities.append({
                    'type': 'spot_to_p2p',
                    'market': 'OKX P2P',
                    'action': 'Buy Spot, Sell P2P',
                    'profit_percentage': analysis['okx_premium'],
                    'spot_price': spot_price,
                    'p2p_price': analysis['okx_sell_price']
                })

            analysis['arbitrage_opportunities'] = opportunities
            analysis['opportunity_count'] = len(opportunities)

            return analysis

        except Exception as e:
            print(f"Error analyzing spot premium: {str(e)}")
            return None

    def find_cross_exchange_opportunities(self, 
                                        binance_data: Dict, 
                                        okx_data: Dict) -> List[Dict]:
        """Find arbitrage opportunities between Binance and OKX P2P markets"""
        try:
            opportunities = []

            # Extract price data
            binance_buy = binance_data['buy_offer']['price']
            binance_sell = binance_data['sell_offer']['price']
            okx_buy = okx_data['buy_offer']['price']
            okx_sell = okx_data['sell_offer']['price']

            # Cross-exchange arbitrage: Buy on one exchange, sell on another
            
            # Buy Binance P2P, Sell OKX P2P
            if binance_buy < okx_sell:
                profit_percentage = ((okx_sell - binance_buy) / binance_buy) * 100
                if profit_percentage > 0.5:  # Minimum 0.5% profit threshold
                    opportunities.append({
                        'type': 'cross_exchange',
                        'description': 'Buy Binance P2P → Sell OKX P2P',
                        'buy_market': 'Binance P2P',
                        'sell_market': 'OKX P2P',
                        'buy_price': binance_buy,
                        'sell_price': okx_sell,
                        'profit_percentage': profit_percentage,
                        'estimated_profit': okx_sell - binance_buy
                    })

            # Buy OKX P2P, Sell Binance P2P
            if okx_buy < binance_sell:
                profit_percentage = ((binance_sell - okx_buy) / okx_buy) * 100
                if profit_percentage > 0.5:  # Minimum 0.5% profit threshold
                    opportunities.append({
                        'type': 'cross_exchange',
                        'description': 'Buy OKX P2P → Sell Binance P2P',
                        'buy_market': 'OKX P2P',
                        'sell_market': 'Binance P2P',
                        'buy_price': okx_buy,
                        'sell_price': binance_sell,
                        'profit_percentage': profit_percentage,
                        'estimated_profit': binance_sell - okx_buy
                    })

            return opportunities

        except Exception as e:
            print(f"Error finding cross-exchange opportunities: {str(e)}")
            return []

    def calculate_market_depth_analysis(self, 
                                      binance_offers: List[Dict], 
                                      okx_offers: List[Dict]) -> Dict:
        """Analyze market depth across exchanges"""
        try:
            analysis = {
                'timestamp': datetime.now(),
                'binance_depth': self._analyze_market_depth(binance_offers, 'Binance'),
                'okx_depth': self._analyze_market_depth(okx_offers, 'OKX'),
                'comparison': {}
            }

            # Compare market depths
            if analysis['binance_depth'] and analysis['okx_depth']:
                binance_depth = analysis['binance_depth']
                okx_depth = analysis['okx_depth']

                analysis['comparison'] = {
                    'total_volume_difference': binance_depth['total_volume'] - okx_depth['total_volume'],
                    'average_price_difference': binance_depth['average_price'] - okx_depth['average_price'],
                    'liquidity_ratio': binance_depth['total_volume'] / okx_depth['total_volume'] if okx_depth['total_volume'] > 0 else 0,
                    'better_liquidity': 'Binance' if binance_depth['total_volume'] > okx_depth['total_volume'] else 'OKX'
                }

            return analysis

        except Exception as e:
            print(f"Error calculating market depth analysis: {str(e)}")
            return {}

    def _analyze_market_depth(self, offers: List[Dict], exchange: str) -> Optional[Dict]:
        """Analyze depth for a single market"""
        try:
            if not offers:
                return None

            total_volume = 0
            price_sum = 0
            valid_offers = 0

            for offer in offers:
                try:
                    price = float(offer['adv']['price'])
                    amount = float(offer['adv']['surplusAmount'])
                    
                    total_volume += amount
                    price_sum += price
                    valid_offers += 1
                except (KeyError, ValueError, TypeError):
                    continue

            if valid_offers == 0:
                return None

            return {
                'exchange': exchange,
                'total_offers': valid_offers,
                'total_volume': total_volume,
                'average_price': price_sum / valid_offers,
                'min_price': min(float(offer['adv']['price']) for offer in offers if 'adv' in offer and 'price' in offer['adv']),
                'max_price': max(float(offer['adv']['price']) for offer in offers if 'adv' in offer and 'price' in offer['adv'])
            }

        except Exception as e:
            print(f"Error analyzing market depth for {exchange}: {str(e)}")
            return None

    def calculate_historical_performance(self, 
                                       spread_history: List[Dict], 
                                       days: int = 7) -> Dict:
        """Calculate historical performance metrics"""
        try:
            from datetime import datetime, timedelta
            
            cutoff_time = datetime.now() - timedelta(days=days)
            recent_spreads = [
                s for s in spread_history 
                if s['timestamp'] >= cutoff_time
            ]

            if not recent_spreads:
                return {}

            binance_spreads = [
                s for s in recent_spreads 
                if s['spread_data'].get('market') == 'Binance P2P'
            ]
            
            okx_spreads = [
                s for s in recent_spreads 
                if s['spread_data'].get('market') == 'OKX P2P'
            ]

            performance = {
                'period_days': days,
                'total_spreads_recorded': len(recent_spreads),
                'binance': self._calculate_market_performance(binance_spreads),
                'okx': self._calculate_market_performance(okx_spreads),
                'comparison': {}
            }

            # Add comparison metrics
            if performance['binance'] and performance['okx']:
                performance['comparison'] = {
                    'average_spread_difference': performance['binance']['average_spread'] - performance['okx']['average_spread'],
                    'better_average_spread': 'Binance' if performance['binance']['average_spread'] > performance['okx']['average_spread'] else 'OKX',
                    'max_spread_difference': performance['binance']['max_spread'] - performance['okx']['max_spread'],
                    'consistency_difference': performance['binance']['spread_std'] - performance['okx']['spread_std']
                }

            return performance

        except Exception as e:
            print(f"Error calculating historical performance: {str(e)}")
            return {}

    def _calculate_market_performance(self, spreads: List[Dict]) -> Optional[Dict]:
        """Calculate performance metrics for a single market"""
        try:
            if not spreads:
                return None

            spread_percentages = [s['spread_data']['spread_percentage'] for s in spreads]
            
            if not spread_percentages:
                return None

            # Calculate statistics
            import statistics
            
            return {
                'total_spreads': len(spread_percentages),
                'average_spread': statistics.mean(spread_percentages),
                'median_spread': statistics.median(spread_percentages),
                'max_spread': max(spread_percentages),
                'min_spread': min(spread_percentages),
                'spread_std': statistics.stdev(spread_percentages) if len(spread_percentages) > 1 else 0,
                'profitable_spreads': len([s for s in spread_percentages if s > 1.0]),  # Spreads > 1%
                'profitability_rate': len([s for s in spread_percentages if s > 1.0]) / len(spread_percentages) * 100
            }

        except Exception as e:
            print(f"Error calculating market performance: {str(e)}")
            return None
