import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import pandas as pd

class DataManager:
    """Enhanced data manager for multi-market P2P and spot data"""

    def __init__(self, 
                 data_file: str = "spread_data.json", 
                 followed_offers_file: str = "followed_offers.json",
                 spot_analysis_file: str = "spot_analysis.json"):
        self.data_file = data_file
        self.followed_offers_file = followed_offers_file
        self.spot_analysis_file = spot_analysis_file
        self.spread_history = self._load_spread_data()
        self.followed_offers = self._load_followed_offers()
        self.spot_analysis = self._load_spot_analysis()
        self.scan_statistics = []

    def _load_spread_data(self) -> List[Dict]:
        """Load spread data from file"""
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for item in data:
                        if isinstance(item['timestamp'], str):
                            item['timestamp'] = datetime.fromisoformat(item['timestamp'])
                    return data
            return []
        except Exception as e:
            print(f"Error loading spread data: {str(e)}")
            return []

    def _save_spread_data(self):
        """Save spread data to file"""
        try:
            data_to_save = []
            for item in self.spread_history:
                item_copy = item.copy()
                if isinstance(item_copy['timestamp'], datetime):
                    item_copy['timestamp'] = item_copy['timestamp'].isoformat()
                if 'spread_data' in item_copy and 'timestamp' in item_copy['spread_data']:
                    if isinstance(item_copy['spread_data']['timestamp'], datetime):
                        item_copy['spread_data']['timestamp'] = item_copy['spread_data']['timestamp'].isoformat()
                data_to_save.append(item_copy)

            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data_to_save, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving spread data: {str(e)}")

    def _load_spot_analysis(self) -> List[Dict]:
        """Load spot analysis data from file"""
        try:
            if os.path.exists(self.spot_analysis_file):
                with open(self.spot_analysis_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for item in data:
                        if isinstance(item['timestamp'], str):
                            item['timestamp'] = datetime.fromisoformat(item['timestamp'])
                    return data
            return []
        except Exception as e:
            print(f"Error loading spot analysis data: {str(e)}")
            return []

    def _save_spot_analysis(self):
        """Save spot analysis data to file"""
        try:
            data_to_save = []
            for item in self.spot_analysis:
                item_copy = item.copy()
                if isinstance(item_copy['timestamp'], datetime):
                    item_copy['timestamp'] = item_copy['timestamp'].isoformat()
                if 'analysis_data' in item_copy and 'timestamp' in item_copy['analysis_data']:
                    if isinstance(item_copy['analysis_data']['timestamp'], datetime):
                        item_copy['analysis_data']['timestamp'] = item_copy['analysis_data']['timestamp'].isoformat()
                data_to_save.append(item_copy)

            with open(self.spot_analysis_file, 'w', encoding='utf-8') as f:
                json.dump(data_to_save, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving spot analysis data: {str(e)}")

    def _load_followed_offers(self) -> List[Dict]:
        """Load followed offers from file"""
        try:
            if os.path.exists(self.followed_offers_file):
                with open(self.followed_offers_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for offer in data:
                        if isinstance(offer.get('added_time'), str):
                            offer['added_time'] = datetime.fromisoformat(offer['added_time'])
                        if isinstance(offer.get('last_seen'), str):
                            offer['last_seen'] = datetime.fromisoformat(offer['last_seen'])
                        if isinstance(offer.get('last_status_change'), str):
                            offer['last_status_change'] = datetime.fromisoformat(offer['last_status_change'])
                    return data
            return []
        except Exception as e:
            print(f"Error loading followed offers: {str(e)}")
            return []

    def _save_followed_offers(self):
        """Save followed offers to file"""
        try:
            data_to_save = []
            for offer in self.followed_offers:
                offer_copy = offer.copy()
                if isinstance(offer_copy.get('added_time'), datetime):
                    offer_copy['added_time'] = offer_copy['added_time'].isoformat()
                if isinstance(offer_copy.get('last_seen'), datetime):
                    offer_copy['last_seen'] = offer_copy['last_seen'].isoformat()
                if isinstance(offer_copy.get('last_status_change'), datetime):
                    offer_copy['last_status_change'] = offer_copy['last_status_change'].isoformat()
                data_to_save.append(offer_copy)

            with open(self.followed_offers_file, 'w', encoding='utf-8') as f:
                json.dump(data_to_save, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving followed offers: {str(e)}")

    def add_spread_data(self, spread_data: Dict):
        """Add new spread data to history"""
        try:
            record = {
                'timestamp': datetime.now(),
                'spread_data': spread_data
            }
            self.spread_history.append(record)

            # Keep only last 1000 records to prevent file bloat
            if len(self.spread_history) > 1000:
                self.spread_history = self.spread_history[-1000:]

            self._save_spread_data()
        except Exception as e:
            print(f"Error adding spread data: {str(e)}")

    def add_spot_analysis(self, analysis_data: Dict):
        """Add new spot analysis data"""
        try:
            record = {
                'timestamp': datetime.now(),
                'analysis_data': analysis_data
            }
            self.spot_analysis.append(record)

            # Keep only last 500 records
            if len(self.spot_analysis) > 500:
                self.spot_analysis = self.spot_analysis[-500:]

            self._save_spot_analysis()
        except Exception as e:
            print(f"Error adding spot analysis data: {str(e)}")

    def get_latest_spreads(self, limit: int = 10) -> List[Dict]:
        """Get the most recent spread data"""
        return sorted(self.spread_history, key=lambda x: x['timestamp'], reverse=True)[:limit]

    def get_latest_spreads_by_market(self, market: str, limit: int = 10) -> List[Dict]:
        """Get latest spreads filtered by market"""
        filtered_spreads = [
            record for record in self.spread_history 
            if record['spread_data'].get('market') == market
        ]
        return sorted(filtered_spreads, key=lambda x: x['timestamp'], reverse=True)[:limit]

    def get_latest_spot_analysis(self, limit: int = 10) -> List[Dict]:
        """Get the most recent spot analysis data"""
        return sorted(self.spot_analysis, key=lambda x: x['timestamp'], reverse=True)[:limit]

    def get_recent_spreads_all_markets(self, hours: int = 24) -> List[Dict]:
        """Get recent spreads from all markets within specified hours"""
        since_time = datetime.now() - timedelta(hours=hours)
        return [
            record for record in self.spread_history
            if record['timestamp'] >= since_time
        ]

    def add_scan_statistics(self, scan_stats: Dict):
        """Add scan statistics to history"""
        try:
            self.scan_statistics.append(scan_stats)
            # Keep only last 50 scan statistics
            if len(self.scan_statistics) > 50:
                self.scan_statistics = self.scan_statistics[-50:]
        except Exception as e:
            print(f"Error adding scan statistics: {str(e)}")

    def get_spreads_since(self, since_time: datetime) -> List[Dict]:
        """Get spread data since a specific time"""
        return [
            record for record in self.spread_history
            if record['timestamp'] >= since_time
        ]

    def add_followed_offer(self, offer_id: str, offer_data: Dict) -> bool:
        """Add an offer to the followed list"""
        try:
            # Check if already following
            if any(f['id'] == offer_id for f in self.followed_offers):
                return False

            followed_offer = {
                'id': offer_id,
                'trader': offer_data.get('trader', 'Unknown'),
                'type': offer_data.get('type', 'UNKNOWN'),
                'price': offer_data.get('price', 0.0),
                'amount': offer_data.get('amount', '0'),
                'asset': offer_data.get('asset', 'USDT'),
                'fiat': offer_data.get('fiat', 'PEN'),
                'market': offer_data.get('market', 'Unknown'),
                'completion_rate': offer_data.get('completion_rate', 0.0),
                'orders_count': offer_data.get('orders_count', 0),
                'link': offer_data.get('link', ''),
                'status': 'Active',
                'added_time': datetime.now().isoformat(),
                'last_seen': datetime.now().isoformat(),
                'last_status_change': datetime.now().isoformat(),
                'price_history': [{'timestamp': datetime.now().isoformat(), 'price': offer_data.get('price', 0.0)}],
                'status_changes': [{'timestamp': datetime.now().isoformat(), 'status': 'Active', 'reason': 'Added to tracking'}]
            }

            self.followed_offers.append(followed_offer)
            self._save_followed_offers()
            return True

        except Exception as e:
            print(f"Error adding followed offer: {str(e)}")
            return False

    def remove_followed_offer(self, offer_id: str) -> bool:
        """Remove an offer from the followed list"""
        try:
            initial_count = len(self.followed_offers)
            self.followed_offers = [f for f in self.followed_offers if f['id'] != offer_id]

            if len(self.followed_offers) < initial_count:
                self._save_followed_offers()
                return True
            return False

        except Exception as e:
            print(f"Error removing followed offer: {str(e)}")
            return False

    def update_followed_offer_status(self, offer_id: str, new_status: str, current_offers: Optional[List[Dict]] = None):
        """Update the status of a followed offer"""
        try:
            for offer in self.followed_offers:
                if offer['id'] == offer_id:
                    old_status = offer['status']
                    offer['status'] = new_status
                    offer['last_status_change'] = datetime.now().isoformat()

                    if 'status_changes' not in offer:
                        offer['status_changes'] = []

                    offer['status_changes'].append({
                        'timestamp': datetime.now().isoformat(),
                        'status': new_status,
                        'previous_status': old_status,
                        'reason': 'Automatic update'
                    })

                    # Keep only last 20 status changes
                    if len(offer['status_changes']) > 20:
                        offer['status_changes'] = offer['status_changes'][-20:]

                    # Update last_seen if active
                    if new_status == 'Active':
                        offer['last_seen'] = datetime.now().isoformat()

                        # Update price if current offers data is available
                        if current_offers:
                            current_offer = next((o for o in current_offers if o['adv']['advNo'] == offer_id), None)
                            if current_offer:
                                new_price = float(current_offer['adv']['price'])
                                if abs(new_price - offer['price']) > 0.0001:  # Price changed
                                    if 'price_history' not in offer:
                                        offer['price_history'] = []

                                    offer['price_history'].append({
                                        'timestamp': datetime.now().isoformat(),
                                        'price': new_price,
                                        'previous_price': offer['price']
                                    })

                                    # Keep only last 50 price changes
                                    if len(offer['price_history']) > 50:
                                        offer['price_history'] = offer['price_history'][-50:]

                                    offer['price'] = new_price

                    self._save_followed_offers()
                    return True
            return False

        except Exception as e:
            print(f"Error updating followed offer status: {str(e)}")
            return False

    def get_followed_offers(self, status_filter: Optional[str] = None) -> List[Dict]:
        """Get followed offers, optionally filtered by status"""
        try:
            if status_filter:
                return [offer for offer in self.followed_offers if offer['status'] == status_filter]
            return self.followed_offers
        except Exception as e:
            print(f"Error getting followed offers: {str(e)}")
            return []

    def get_statistics(self) -> Dict:
        """Get comprehensive statistics about stored data"""
        try:
            stats = {
                'spreads': {
                    'total': len(self.spread_history),
                    'Binance P2P': len([s for s in self.spread_history if s['spread_data'].get('market') == 'Binance P2P']),
                    'OKX P2P': len([s for s in self.spread_history if s['spread_data'].get('market') == 'OKX P2P'])
                },
                'followed_offers': {
                    'total': len(self.followed_offers),
                    'active': len([o for o in self.followed_offers if o['status'] == 'Active']),
                    'inactive': len([o for o in self.followed_offers if o['status'] == 'Inactive'])
                },
                'spot_analysis': {
                    'total': len(self.spot_analysis)
                }
            }
            return stats
        except Exception as e:
            print(f"Error getting statistics: {str(e)}")
            return {}

    def cleanup_old_data(self, days_to_keep: int = 7):
        """Clean up old data to prevent file bloat"""
        try:
            cutoff_time = datetime.now() - timedelta(days=days_to_keep)

            # Clean up spread history
            initial_count = len(self.spread_history)
            self.spread_history = [
                record for record in self.spread_history
                if record['timestamp'] > cutoff_time
            ]

            if len(self.spread_history) < initial_count:
                self._save_spread_data()
                print(f"Cleaned up {initial_count - len(self.spread_history)} old spread records")

            # Clean up spot analysis
            initial_spot_count = len(self.spot_analysis)
            self.spot_analysis = [
                record for record in self.spot_analysis
                if record['timestamp'] > cutoff_time
            ]

            if len(self.spot_analysis) < initial_spot_count:
                self._save_spot_analysis()
                print(f"Cleaned up {initial_spot_count - len(self.spot_analysis)} old spot analysis records")

            # Clean up inactive followed offers older than 30 days
            cutoff_time_followed = datetime.now() - timedelta(days=30)
            initial_followed_count = len(self.followed_offers)

            self.followed_offers = [
                offer for offer in self.followed_offers
                if not (offer['status'] == 'Inactive' and 
                       isinstance(offer.get('last_seen'), datetime) and 
                       offer['last_seen'] < cutoff_time_followed)
            ]

            if len(self.followed_offers) < initial_followed_count:
                self._save_followed_offers()
                print(f"Cleaned up {initial_followed_count - len(self.followed_offers)} inactive followed offers")

        except Exception as e:
            print(f"Error during cleanup: {str(e)}")
