import csv
import itertools
import logging
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

import orjson
import yaml
from rich.logging import RichHandler


def setup_logs():
    logging.basicConfig(
        level=os.getenv('ISIMIP_LOG_LEVEL', 'WARNING'),
        format='%(message)s',
        datefmt='[%X]',
        handlers=[
            RichHandler(
                show_time=os.getenv('ISIMIP_SHOW_TIME', False),
                show_path=os.getenv('ISIMIP_SHOW_PATH', False),
            )
        ],
    )


def get_commit_hash():
    return (
        subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'],
        )
        .decode()
        .strip()
    )


def get_commit_date():
    commit_date = (
        subprocess.check_output(
            ['git', 'show', '-s', '--format=%ci', 'HEAD'],
        )
        .decode()
        .strip()
    )
    return datetime.strptime(commit_date, '%Y-%m-%d %H:%M:%S %z').strftime('%d %B %Y')


def get_specifier_list(row):
    specifier = row.get('specifier')
    specifier_alias = row.get('specifier_alias')

    if isinstance(specifier_alias, list):
        return [specifier, *specifier_alias]
    elif isinstance(specifier_alias, str):
        return [specifier, specifier_alias]
    else:
        return [specifier]


def get_sector_model_paths(definitions, path):
    parts = path.with_suffix('').parts
    if len(parts) == 4:
        root, simulation_round, product, sector = parts
        if product == 'OutputData':
            for model_definition in filter(lambda d: d.get('primary_sector') == sector, definitions['model']):
                yield Path(root, simulation_round, product, model_definition['title'])


def get_sector_model_pattern_dict(definitions, model_path, link_path, pattern_dict):
    _, simulation_round, product, model = model_path.parts
    model_definition = next(d for d in definitions['model'] if d['title'] == model)

    return {
        **pattern_dict,
        'links': {
            'path': link_path,
            'items': [
                {
                    'specifiers': {'sector': sector},
                    'filter': {
                        'variable': [
                            specifier
                            for row in filter_rows(definitions['variable'], simulation_round, product, sector=sector)
                            for specifier in get_specifier_list(row)
                        ]
                    },
                }
                for sector in model_definition['sectors']
            ],
        },
    }


def filter_rows(rows, simulation_round, product, category=None, sector=None):
    for row in rows:
        if 'simulation_rounds' not in row or simulation_round in row['simulation_rounds']:
            if 'products' not in row or product in row['products']:
                if category is not None:
                    if 'categories' not in row or category in row['categories']:
                        yield row
                elif sector is not None:
                    if 'sectors' not in row or sector == 'index' or sector in row['sectors']:
                        yield row
                else:
                    yield row


def filter_row(row, simulation_round, product, category=None, sector=None):
    values = {}
    for key, value in row.items():
        if isinstance(value, dict):
            values[key] = value.get(simulation_round) or value.get(product)

            if category is not None:
                values[key] = values[key] or value.get(category)

            if sector is not None:
                values[key] = values[key] or value.get(sector)

            if values[key] is None:
                if sector == 'index':
                    # always use the full dict
                    values[key] = value
                else:
                    # try the other key or take the full dict
                    values[key] = value.get('other') or value

        else:
            values[key] = value

    return values


def compute_subtitles(definition, climate_scenarios):
    subtitles = []

    for period in ['pre-industrial', 'historical', 'future']:
        period_definition = definition.get(period)
        if period_definition and isinstance(period_definition, dict):
            climate = [period_definition.get('climate')]
            for climate_scenario in climate_scenarios:
                if climate_scenario['specifier'] == period_definition.get('climate'):
                    climate = get_specifier_list(climate_scenario)
                    break

            soc = [period_definition.get('soc')]
            sens = [period_definition.get('climate_sens') or period_definition.get('soc_sens') or 'default']

            for permutation in itertools.product(climate, soc, sens):
                subtitle = '_'.join(permutation)
                if subtitle not in subtitles:
                    subtitles.append(subtitle)

    return subtitles


def read_yaml_file(file_path):
    logging.debug('read %s', file_path)
    try:
        return yaml.load(file_path.read_text(encoding='utf-8'), Loader=yaml.CSafeLoader)
    except AttributeError:
        return yaml.load(file_path.read_text(encoding='utf-8'), Loader=yaml.SafeLoader)


def read_definitions():
    definitions_path = Path('definitions')
    definitions = {}
    for file_path in definitions_path.iterdir():
        if file_path.is_dir():
            definitions[file_path.stem] = []
            for group_path in file_path.iterdir():
                if group_path.suffix == '.yaml':
                    definitions[file_path.stem] += read_yaml_file(group_path) or []
        elif file_path.suffix == '.yaml':
            definitions[file_path.stem] = read_yaml_file(file_path) or []

    # add subtitles to experiments
    for definition in definitions['experiments']:
        definition['subtitles'] = compute_subtitles(definition, definitions['climate_scenario'])

    return definitions


def read_patterns(simulation_rounds, sectors):
    patterns = {}

    for simulation_round in simulation_rounds:
        patterns[simulation_round['specifier']] = {}
        for sector in sectors:
            if sector.get('simulation_rounds') is None or simulation_round in sector.get('simulation_rounds'):
                pattern_path = (
                    Path('pattern')
                    / simulation_round['specifier']
                    / 'OutputData'
                    / '{}.yaml'.format(sector['specifier'])
                )

                try:
                    pattern = read_yaml_file(pattern_path)
                    patterns[simulation_round['specifier']][sector['specifier']] = re.sub(r'\s+', '', pattern['file'])
                except FileNotFoundError:
                    patterns[simulation_round['specifier']][sector['specifier']] = (
                        'No pattern has been defined for this simulation round and sector, yet.'
                    )

    return patterns


def write_json(output_path, output):
    logging.info('write %s', output_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'wb') as fp:
        fp.write(orjson.dumps(output, option=orjson.OPT_INDENT_2))


def write_csv(output_path, output, fieldnames):
    logging.info('write %s', output_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8', newline='') as fp:
        writer = csv.DictWriter(fp, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(output)

def clean_dict(d):
    return {k: v for k, v in d.items() if v}
