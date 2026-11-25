from pathlib import Path

from utils import get_commit_hash, get_sector_model_paths, read_definitions, read_yaml_file, setup_logs, write_json

setup_logs()


def main():
    commit_hash = get_commit_hash()
    definitions = read_definitions()

    for tree_path in Path('tree').rglob('**/*.yaml'):
        # open and read tree
        tree_data = read_yaml_file(tree_path)

        # create tree dict
        tree = {
            'commit': commit_hash,
            'identifiers': [identifier.replace(' ', '') for identifier in tree_data],
        }

        # write tree as json
        write_json(Path('output', tree_path).with_suffix('.json'), tree)

        # write model specific trees
        for model_path in get_sector_model_paths(definitions, tree_path):
            write_json(Path('output', model_path).with_suffix('.json'), tree)

if __name__ == '__main__':
    main()
