import re
from pathlib import Path

from utils import (
    get_commit_hash,
    get_sector_model_paths,
    get_sector_model_pattern_dict,
    read_definitions,
    read_yaml_file,
    setup_logs,
    write_json,
)

setup_logs()


def main():
    commit_hash = get_commit_hash()
    definitions = read_definitions()

    for pattern_path in Path('pattern').rglob('**/*.yaml'):
        # open and read pattern
        pattern = read_yaml_file(pattern_path)

        suffix = pattern.get('suffix') or ['.nc']

        default_path_pattern = """
            (?P<simulation_round>[A-Za-z0-9]+)
            /(?P<product>[A-Za-z]+)
            /(?P<model>[A-Za-z0-9-+._]+)
            /(?P<climate_forcing>[a-z0-9-]+)
            /(?P<period>[a-z0-9-_]+)"""

        default_link_path = '{simulation_round}/{product}/{sector}/{model}/{climate_forcing}/{period}'

        path_pattern = pattern.get('path', default_path_pattern) + '$'
        dataset_pattern = '^' + pattern['dataset']
        file_pattern = '^' + pattern['file'] + '(' + '|'.join(suffix) + ')$'

        # remove whitespaces
        path_pattern = re.sub(r'\s+', '', path_pattern)
        dataset_pattern = re.sub(r'\s+', '', dataset_pattern)
        file_pattern = re.sub(r'\s+', '', file_pattern)

        pattern_dict = {
            'commit': commit_hash,
            'path': path_pattern,
            'dataset': dataset_pattern,
            'file': file_pattern,
            'suffix': suffix,
            'specifiers': pattern.get('specifiers', {}),
            'specifiers_map': pattern.get('specifiers_map', {}),
        }

        # write pattern as json
        write_json(Path('output', pattern_path).with_suffix('.json'), pattern_dict)

        # write model specific patterns, with links for all sectors of the model
        for model_path in get_sector_model_paths(definitions, pattern_path):
            link_path = pattern.get('link_path', default_link_path)
            model_pattern_dict = get_sector_model_pattern_dict(definitions, model_path, link_path, pattern_dict)
            write_json(Path('output', model_path).with_suffix('.json'), model_pattern_dict)


if __name__ == '__main__':
    main()
