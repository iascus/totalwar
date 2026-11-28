from pprint import pprint
import json

import numpy as np
import pandas as pd

from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font
from openpyxl.utils.dataframe import dataframe_to_rows

special_categories = ['rakarth_beasts', 'crafted', 'tech_lab', 'chieftain', 'blessed_spawning', 'mistwalker', 'elector_counts']

def set_column_widths(ws, width_mappings):
    """
    Set column widths based on column names and character widths.

    Args:
        ws: openpyxl worksheet
        width_mappings (dict): Dictionary mapping column names to character widths
    """
    # Find column indices for the specified columns
    for col_idx, cell in enumerate(ws[1], 1):  # Header row
        col_name = cell.value
        if col_name in width_mappings:
            # Convert column index to letter
            from openpyxl.utils import get_column_letter
            col_letter = get_column_letter(col_idx)
            ws.column_dimensions[col_letter].width = width_mappings[col_name]


def write_dataframe_to_excel_with_formatting(df, filename='by_faction.xlsx'):
    """
    Write DataFrame to Excel with conditional formatting on 'name' column
    based on 'offence' and 'defence' column values.

    Args:
        df (pd.DataFrame): DataFrame containing 'name', 'offence', and 'defence' columns
        filename (str): Output Excel filename
    """

    # Define color mappings
    offence_to_background = {
        'AI': 'FFF2CC',  # light yellow 255 242 204
        'AP': 'FCE4D6',  # light red 252 228 214
        'AP & AL': 'F0E1FF',  # light purple 240 225 255
        'AL': 'DDEBF7',  # light blue 221 235 247
        'MA': 'E2EFDA'  # light green 226 239 218
    }

    defence_to_foreground = {
        'Armoured': 'C00000',  # dark red 192 0 0
        'Armoured & Shielded': '9900CC',  # dark purple 153 0 204
        'Shielded': '4472C4'  # dark blue 68 114 196
    }

    # Create a new workbook and worksheet
    wb = Workbook()
    ws = wb.active
    ws.title = "Data"

    # Write DataFrame to worksheet
    for r in dataframe_to_rows(df, index=False, header=True):
        ws.append(r)

    # Find the column index for 'name'
    name_col_idx = None
    for idx, cell in enumerate(ws[1], 1):  # Header row
        if cell.value == 'name':
            name_col_idx = idx
            break

    if name_col_idx is None:
        raise ValueError("'name' column not found in DataFrame")

    # Find the column index for 'unit_size'
    unit_size_col_idx = None
    for idx, cell in enumerate(ws[1], 1):  # Header row
        if cell.value == 'unit_size':
            unit_size_col_idx = idx
            break

    # Apply formatting to each row (skip header)
    for row_idx in range(2, ws.max_row + 1):
        # Get the values for this row
        row_data = {}
        for col_idx, cell in enumerate(ws[1], 1):  # Get column headers
            row_data[cell.value] = ws.cell(row=row_idx, column=col_idx).value

        offence_val = row_data.get('offence')
        defence_val = row_data.get('defence')
        special_category_val = row_data.get('special_category')

        # Get the cell in the 'name' column for this row
        name_cell = ws.cell(row=row_idx, column=name_col_idx)

        # Apply background color based on offence
        background_color = offence_to_background.get(offence_val)
        if background_color:
            name_cell.fill = PatternFill(start_color=background_color,
                                         end_color=background_color,
                                         fill_type='solid')

        # Apply foreground color based on defence
        foreground_color = defence_to_foreground.get(defence_val)
        if foreground_color:
            name_cell.font = Font(color=foreground_color)

        # Apply special formatting for renown units
        if special_category_val == 'renown' and unit_size_col_idx:
            unit_size_cell = ws.cell(row=row_idx, column=unit_size_col_idx)
            unit_size_cell.fill = PatternFill(start_color='D9E1F2',  # 217 225 242
                                              end_color='D9E1F2',
                                              fill_type='solid')

        # Apply special formatting for crafted units
        if special_category_val in special_categories and unit_size_col_idx:
            unit_size_cell = ws.cell(row=row_idx, column=unit_size_col_idx)
            unit_size_cell.fill = PatternFill(start_color='DDEBF7',  # 221 235 247
                                              end_color='DDEBF7',
                                              fill_type='solid')
    # Set column widths
    column_widths = {
        'faction': 38,
        'class': 22,
        'name': 45,
        'brackets': 20,
        'on': 22
    }
    set_column_widths(ws, column_widths)

    # Save the workbook
    wb.save(filename)
    print(f"Excel file saved as '{filename}' with conditional formatting applied.")


def process(stats):
    stats['factions'] = stats['factions'].apply(lambda val_list: [val['key'] for val in val_list])
    factions = stats[['key', 'factions']].explode(['factions']).rename({'factions': 'faction'}, axis=1)
    stats = stats.dropna(subset=['name'])
    stats['attributes'] = stats['attributes'].apply(
        lambda val_list: [val['bullet_text'].split('||')[0] for val in val_list])
    stats['melee_ap'] = stats['primary_melee_weapon'].apply(
        lambda val: (val['ap_ratio'] or 0) > 0.5 if val else False
    )
    stats['melee_dmg'] = stats['primary_melee_weapon'].apply(
        lambda val: val['damage'] if val else None
    )
    stats['melee_magical'] = stats['primary_melee_weapon'].apply(
        lambda val: val['is_magical'] or False if val else False
    )
    stats['melee_anti_large'] = stats['primary_melee_weapon'].apply(
        lambda val: (val and val['bonus_v_large'] or 0) > 0
    )
    stats['melee_anti_infantry'] = stats['primary_melee_weapon'].apply(
        lambda val: (val and val['bonus_v_infantry'] or 0) > 0
    )
    stats['missile_ap'] = stats['primary_missile_weapon'].apply(
        lambda val: (val and val['projectile']['ap_ratio'] or 0) > 0.5
    )
    stats['missile_dmg'] = stats['primary_missile_weapon'].apply(
        lambda val: val['damage'] if val else None
    )
    stats['missile_ammo'] = stats['primary_missile_weapon'].apply(
        lambda val: val['ammo'] if val else None
    )
    stats['missile_magical'] = stats['primary_missile_weapon'].apply(
        lambda val: val['is_magical'] or False if val else False
    )
    stats['missile_anti_large'] = stats['primary_missile_weapon'].apply(
        lambda val: (val and val['projectile']['bonus_v_large'] or 0) > 0
    )
    stats['missile_anti_infantry'] = stats['primary_missile_weapon'].apply(
        lambda val: (val and val['projectile']['bonus_v_large'] or 0) > 0
    )
    stats['health'] += stats['barrier_health']
    stats['armoured'] = stats['armour'] > 70
    stats['shielded'] = stats['parry_chance'] > 0
    stats['is_expendable'] = stats['attributes'].apply(lambda val_list: 'Expendable' in val_list)
    stats['has_charge_defence'] = stats['attributes'].apply(
        lambda val_list: any(attribute in val_list for attribute in [
            'Charge Defence vs. Large', 'Charge Reflection', 'Expert Charge Defence',
        ])
    )
    stats['has_ap_attack'] = stats['melee_ap'] | stats['missile_ap']
    stats['has_magical_attack'] = stats['melee_magical'] | stats['missile_magical']
    stats['offence'] = np.where(
        stats['has_ap_attack'],
        np.where(stats['melee_anti_large'], 'AP & AL', 'AP'),
        np.where(
            stats['melee_anti_large'] | stats['missile_anti_large'], 'AL',
            np.where(
                stats['melee_anti_infantry'] | stats['missile_anti_infantry'], 'AI',
                np.where(stats['has_magical_attack'], 'MA', '')
            )
        )
    )
    stats['defence'] = np.where(
        stats['armoured'],
        np.where(stats['shielded'], 'Armoured & Shielded', 'Armoured'),
        np.where(stats['shielded'], 'Shielded', '')
    )
    stats['class'] = stats.apply(get_class, axis=1)
    for god in ['Khorne', 'Nurgle', 'Tzeentch', 'Slaanesh']:
        stats[god.lower()] = stats.attributes.apply(lambda attrs: 'Y' if f'Mark of {god}' in attrs else '')
    stats = stats.drop([
        'barrier_health',
        'factions',
        'attributes',
        'primary_melee_weapon',
        'primary_missile_weapon',
    ], axis=1)

    stats[['name', 'on']] = stats['name'].str.split(' on ', n=1, regex=False, expand=True)
    stats[['name', 'brackets']] = stats['name'].str.split(' (', n=1, regex=False, expand=True)
    stats['brackets'] = stats['brackets'].str.replace(')', '')
    stats['special'] = ''
    renown = stats['special_category'].isin(['renown'] + special_categories) & (~stats['brackets'].isna())
    stats.loc[renown, ['name', 'special']] = stats.loc[renown, ['brackets', 'name']].values
    stats.loc[renown, ['brackets']] = ''

    cols = [
        'faction', 'class', 'name', 'on', 'brackets', 'unit_size', 'special_category', 'special',
        'khorne', 'nurgle', 'tzeentch', 'slaanesh',
        'offence', 'defence', 'caste', 'category', 'multiplayer_cost', 'entity_size', 'key', 'fly_speed',
    ]
    by_faction = pd.merge(factions, stats, on='key', how='left')[cols]
    by_faction = by_faction.fillna('00000').sort_values([
        'faction',
        'class',
        'name',
        'multiplayer_cost',
        'on',
        'brackets',
    ]).replace('00000', '')[cols]

    return by_faction


def read_json_file():
    with open('data/stats.json', encoding='utf8') as json_file:
        stats = json.load(json_file)
    stats_raw = pd.DataFrame(stats)
    pprint(stats_raw.columns.tolist())
    stats = stats_raw.drop([
        'tww_version',
        'rank',
        'fatigue',
        'category_icon',
        'category_tooltip',
        'fatigue_modifier',
        'singleplayer_cost',
        'singleplayer_upkeep',
        'create_time',
        'bullet_points',
        'is_high_threat',
        'can_siege',
        'turn_speed',
        'charge_speed',
        'flying_charge_speed',
        'acceleration',
        'deceleration',
        'combat_reaction_radius',
        'hit_reactions_ignore_chance',
        'knock_interrupts_ignore_chance',
        'accuracy',
        'reload',
        'ground_stat_effect_group',
        'abilities',
        'spells',
        'can_skirmish',
        'unit_card',
        'secondary_missile_weapon',
    ], axis=1)
    return stats


_sorted_classes = {
    'Lord': '00. Lord',
    'Hero': '01. Hero',
    'Spear Infantry': '02. Spear Infantry',
    'Melee Infantry': '03. Melee Infantry',
    'Hybrid Infantry': '04. Hybrid Infantry',
    'Missile Infantry': '05. Missile Infantry',
    'War Beast': '06. War Beast',
    'Melee Cavalry': '07. Melee Cavalry',
    'Shock Cavalry': '08. Shock Cavalry',
    'Missile Cavalry': '09. Missile Cavalry',
    'Chariot': '10. Chariot',
    'Monstrous Infantry': '11. Monstrous Infantry',
    'Monstrous Missile Infantry': '12. Monstrous Missile Infantry',
    'Monstrous Cavalry': '13. Monstrous Cavalry',
    'Flying War Beasts': '14. Flying War Beasts',
    'Flying Cavalry': '15. Flying Cavalry',
    'Flying Missile Cavalry': '16. Flying Missile Cavalry',
    'SEM': '17. SEM',
    'Missile SEM': '18. Missile SEM',
    'Flying SEM': '19. Flying SEM',
    'Support': '20. Support',
    'Artillery': '21. Artillery',
}

def get_class(row):

    cls = row['caste']
    if row['key'] == 'wh_main_nor_cav_chaos_chariot' or row['category'] == 'Chariot':
        cls = 'Chariot'
    if (cls in ['Melee Infantry', 'Missile Infantry']
        and row['category'] not in ['Weapon Team', 'Flamethrower Infantry']
    and row['missile_ammo'] > 1
    and (
            (row['missile_ammo'] > 5 and row['melee_attack'] > 20 and row['melee_defence'] > 20)
            or row['category'] in ['Close-Quarters Infantry', 'Close-Quarters Missile Infantry', 'Melee Infantry', 'Missile & Spear Infantry']
        )
    ):
        cls = 'Hybrid Infantry'
    if any(word in row['category'] for word in [
        'Catapult', 'Siege Artillery', 'Field Artillery', 'Magical Artillery', 'Field Gun', 'Rocket Battery', 'Rocket Launcher', 'Specialist Artillery',
    ]) or any(word in row['name'] for word in ['Luminark', 'Mortar', 'Skullcannon']):
        cls = 'Artillery'
    if row['category'] == 'Monstrous Missile Beasts' and row['entity_size'] != 'large':
        cls = 'Missile Cavalry'
    if row['category'] in ['War Beasts', 'Spider']:
        cls = 'War Beast'
    if row['caste'] == 'Melee Infantry' and row['entity_size'] == 'large':
        cls = 'Monstrous Infantry'
    if (row['caste'] == 'Monster' and row['unit_size'] > 1) or (row['caste'] == 'Melee Cavalry' and row['entity_size'] == 'large') or (row['caste'] == 'Monstrous Infantry' and row['category'] == 'Monstrous Missile Beasts'):
        cls = 'Monstrous Cavalry'
    if row['caste'] in ['Melee Infantry', 'Missile Infantry', 'War Beast', 'Monster', 'War Machine', 'Flying War Machine'] and row['unit_size'] == 1:
        cls = 'SEM'
    if row['category'] in ['War Machine', 'Chariot', 'Flying Missile Chariot'] and row['caste'] == 'Chariot' and row['unit_size'] == 1:
        cls = 'SEM'
    if row['category'] in ['Magic Chariot', 'Support Infantry'] or 'War Drum' in row['name']:
        cls = 'Support'
    if row['fly_speed'] > 0 and cls != 'Chariot':
        cls = f'Flying {cls}'
    if row['category'] in ['Flying War Beasts'] or (cls == 'Flying Monstrous Infantry' and row['entity_size'] in ['medium', 'small']):
        cls = 'Flying War Beasts'
    if row['category'] in ['Flying Missile Cavalry', 'Flying Missile War Beasts', 'Flying Pistol Cavalry']:
        cls = 'Flying Missile Cavalry'
    if cls in ['Flying Monstrous Infantry', 'Flying Monstrous Cavalry', 'Flying War Machine']:
        cls = 'Flying Cavalry'
    if cls == 'SEM' and row['missile_ammo'] > 1:
        cls = f'Missile {cls}'
    if row['caste'] in ['Lord', 'Hero']:
        cls = row['caste']
    if cls == 'Melee Infantry' and 'AL' in row['offence']:
        cls = 'Spear Infantry'
    cls = _sorted_classes[cls]
    return cls


def main():
    stats = read_json_file()
    by_faction = process(stats)
    by_faction.to_csv('by_faction.csv')
    write_dataframe_to_excel_with_formatting(by_faction)
    print(stats)


if __name__ == '__main__':
    pd.set_option(
        'display.width', 450,
        'display.max_colwidth', 100,
        'display.max_columns', None,
        'display.max_rows', 300,
    )
    main()