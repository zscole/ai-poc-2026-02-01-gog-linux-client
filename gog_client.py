#!/usr/bin/env python3
"""
GOG Linux Client - A proof of concept native Linux client for GOG.com
Demonstrates game browsing, search, and platform filtering functionality.
"""

import requests
import click
import json
from tabulate import tabulate
from typing import List, Dict, Optional


class GOGClient:
    """GOG.com API client for Linux"""
    
    def __init__(self):
        self.catalog_url = "https://catalog.gog.com/v1/catalog"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'GOG-Linux-Client/1.0',
            'Accept': 'application/json'
        })
    
    def get_games(self, limit: int = 20, page: int = 1, 
                  order: str = 'desc:trending', search: str = None) -> Dict:
        """Get games from GOG catalog"""
        params = {
            'limit': limit,
            'page': page,
            'order': order
        }
        
        if search:
            params['search'] = search
            
        try:
            response = self.session.get(self.catalog_url, params=params)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            click.echo(f"Error fetching games: {e}")
            return {"products": [], "productCount": 0}
    
    def check_linux_compatibility(self, game_data: Dict) -> str:
        """Check if game has Linux support indicators"""
        title = game_data.get('title', '').lower()
        
        # Check game features for Linux indicators
        features = game_data.get('features', [])
        feature_names = [f.get('name', '').lower() for f in features if isinstance(f, dict)]
        
        # Check platforms/operating systems
        operating_systems = game_data.get('operatingSystems', [])
        os_names = [os.lower() if isinstance(os, str) else str(os).lower() for os in operating_systems]
        
        if 'linux' in os_names:
            return "Native Linux"
        
        # Check for Steam Deck/Proton compatibility indicators
        if any('steam deck' in name for name in feature_names + [title]):
            return "Steam Deck Compatible"
        
        # Check for common Linux-compatible indicators in title
        linux_indicators = ['linux', 'proton', 'native', 'vulkan', 'opengl']
        for indicator in linux_indicators:
            if indicator in title:
                return "Likely Compatible"
        
        # Check if it's a newer indie game (more likely to support Linux)
        if any(term in title for term in ['indie', '2023', '2024', '2025', '2026']):
            return "Possibly Compatible"
            
        return "Unknown"
    
    def get_price_display(self, game_data: Dict) -> str:
        """Format price for display"""
        price = game_data.get('price')
        if not price:
            return "Free"
        
        # Use the formatted final price string
        final_price_str = price.get('final', '')
        if final_price_str:
            return final_price_str
        
        # Fallback to finalMoney object
        final_money = price.get('finalMoney')
        if final_money:
            amount = final_money.get('amount', '0')
            currency = final_money.get('currency', 'USD')
            
            try:
                amount_float = float(amount)
                if amount_float == 0:
                    return "Free"
                return f"{currency} {amount_float:.2f}"
            except (ValueError, TypeError):
                return final_money.get('amount', 'N/A')
        
        return "N/A"


@click.group()
def cli():
    """GOG Linux Client - Browse and manage GOG games on Linux"""
    pass


@cli.command()
@click.option('--limit', default=10, help='Number of games to show')
@click.option('--page', default=1, help='Page number')
@click.option('--order', default='desc:trending', 
              type=click.Choice(['desc:trending', 'desc:date', 'asc:title', 'desc:title']),
              help='Sort order')
def browse(limit: int, page: int, order: str):
    """Browse popular games on GOG"""
    client = GOGClient()
    
    click.echo(f"Fetching {limit} games (page {page}, order: {order})...")
    data = client.get_games(limit=limit, page=page, order=order)
    
    products = data.get('products', [])
    if not products:
        click.echo("No games found or API error")
        return
    
    table_data = []
    for game in products:
        price_display = client.get_price_display(game)
        linux_compat = client.check_linux_compatibility(game)
        
        # Get operating systems
        os_list = game.get('operatingSystems', [])
        platforms = ', '.join(os_list) if os_list else 'Unknown'
        
        table_data.append([
            game.get('title', 'Unknown')[:35],
            price_display,
            linux_compat,
            platforms[:20]
        ])
    
    headers = ['Game Title', 'Price', 'Linux Status', 'Platforms']
    click.echo(tabulate(table_data, headers=headers, tablefmt='grid'))
    click.echo(f"\nTotal games in catalog: {data.get('productCount', 0):,}")


@cli.command()
@click.argument('query')
@click.option('--limit', default=10, help='Number of results to show')
def search(query: str, limit: int):
    """Search for games by title"""
    client = GOGClient()
    
    click.echo(f"Searching for '{query}'...")
    data = client.get_games(limit=limit, search=query)
    
    products = data.get('products', [])
    if not products:
        click.echo("No games found matching your search")
        return
    
    table_data = []
    for game in products:
        price_display = client.get_price_display(game)
        linux_compat = client.check_linux_compatibility(game)
        
        table_data.append([
            game.get('title', 'Unknown')[:40],
            price_display,
            linux_compat
        ])
    
    headers = ['Game Title', 'Price', 'Linux Status']
    click.echo(tabulate(table_data, headers=headers, tablefmt='grid'))


@cli.command()
def linux_games():
    """Find games with Linux support"""
    client = GOGClient()
    
    click.echo("Scanning for Linux-compatible games...")
    
    # Get multiple pages to find Linux games
    all_games = []
    for page in range(1, 6):  # Check first 5 pages
        data = client.get_games(limit=20, page=page, order='desc:date')
        all_games.extend(data.get('products', []))
        
        if len(data.get('products', [])) < 20:
            break
    
    # Filter for Linux games
    linux_games = []
    for game in all_games:
        compat = client.check_linux_compatibility(game)
        if compat in ['Native Linux', 'Steam Deck Compatible', 'Likely Compatible']:
            linux_games.append(game)
    
    if not linux_games:
        click.echo("No Linux-compatible games found in recent releases")
        return
    
    table_data = []
    for game in linux_games[:15]:  # Show top 15
        price_display = client.get_price_display(game)
        linux_compat = client.check_linux_compatibility(game)
        
        table_data.append([
            game.get('title', 'Unknown')[:35],
            price_display,
            linux_compat
        ])
    
    headers = ['Game Title', 'Price', 'Linux Status']
    click.echo(tabulate(table_data, headers=headers, tablefmt='grid'))
    click.echo(f"\nFound {len(linux_games)} Linux-compatible games from {len(all_games)} scanned")


@cli.command()
@click.argument('game_id')
def details(game_id: str):
    """Get detailed information about a specific game"""
    client = GOGClient()
    
    # Search for the game
    data = client.get_games(limit=1, search=game_id)
    products = data.get('products', [])
    
    if not products:
        click.echo(f"Game '{game_id}' not found")
        return
    
    game = products[0]
    
    click.echo(f"\nGame: {game.get('title', 'Unknown')}")
    click.echo(f"Price: {client.get_price_display(game)}")
    click.echo(f"Linux Status: {client.check_linux_compatibility(game)}")
    
    # Operating systems
    os_list = game.get('operatingSystems', [])
    if os_list:
        click.echo(f"Platforms: {', '.join(os_list)}")
    
    # Features
    features = game.get('features', [])
    if features:
        feature_names = [f.get('name', '') for f in features[:10] if isinstance(f, dict)]
        click.echo(f"Features: {', '.join(feature_names)}")
    
    # Developer/Publisher
    if game.get('developers'):
        dev_names = [d.get('name', '') for d in game['developers'] if isinstance(d, dict)]
        click.echo(f"Developer: {', '.join(dev_names)}")
    
    click.echo(f"Slug: {game.get('slug', 'N/A')}")


@cli.command()
def stats():
    """Show GOG catalog statistics and Linux gaming insights"""
    client = GOGClient()
    
    click.echo("Fetching GOG catalog statistics...")
    data = client.get_games(limit=1)  # Just need totals
    
    total_games = data.get('productCount', 0)
    click.echo(f"Total games in GOG catalog: {total_games:,}")
    
    # Sample games to estimate platform distribution
    sample_data = client.get_games(limit=100, order='desc:date')
    sample_games = sample_data.get('products', [])
    
    if sample_games:
        linux_native = 0
        linux_compatible = 0
        windows_count = 0
        mac_count = 0
        
        for game in sample_games:
            compat = client.check_linux_compatibility(game)
            if compat == 'Native Linux':
                linux_native += 1
            elif compat in ['Steam Deck Compatible', 'Likely Compatible']:
                linux_compatible += 1
            
            # Count platforms
            os_list = game.get('operatingSystems', [])
            os_names = [os.lower() for os in os_list if isinstance(os, str)]
            
            if any('windows' in name for name in os_names):
                windows_count += 1
            if any('mac' in name for name in os_names):
                mac_count += 1
        
        click.echo(f"\nSample analysis ({len(sample_games)} recent games):")
        click.echo(f"  Native Linux games: {linux_native} ({linux_native/len(sample_games)*100:.1f}%)")
        click.echo(f"  Linux-compatible: {linux_compatible} ({linux_compatible/len(sample_games)*100:.1f}%)")
        click.echo(f"  Windows games: {windows_count} ({windows_count/len(sample_games)*100:.1f}%)")
        click.echo(f"  macOS games: {mac_count} ({mac_count/len(sample_games)*100:.1f}%)")
    
    click.echo(f"\nThis demonstrates the need for a native GOG Linux client")
    click.echo(f"to better serve the {linux_native + linux_compatible} Linux-compatible games")
    click.echo(f"and the growing Linux gaming community.")


if __name__ == '__main__':
    cli()