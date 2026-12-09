from pathlib import Path

from utils import (
    filter_row,
    filter_rows,
    get_commit_hash,
    get_sector_model_paths,
    read_definitions,
    setup_logs,
    write_json,
)

setup_logs()


def main():
    commit_hash = get_commit_hash()

    definitions = read_definitions()
    simulation_rounds = [definition['specifier'] for definition in definitions['simulation_round']]
    products = [definition['specifier'] for definition in definitions['product']]
    categories = [definition['specifier'] for definition in definitions['category']]
    sectors = [definition['specifier'] for definition in definitions['sector']]

    for simulation_round in simulation_rounds:
        for product in products:
            if product.endswith('InputData'):
                for category in categories:
                    category_path = Path('definitions', simulation_round, product, category)

                    output_definitions = {'commit': commit_hash}
                    for definition_name, rows in definitions.items():
                        output_definitions[definition_name] = []
                        for row in filter_rows(rows, simulation_round, product, category=category):
                            output_definitions[definition_name].append(
                                filter_row(row, simulation_round, product, category=category)
                            )

                    write_json(Path('output', category_path).with_suffix('.json'), output_definitions)

            else:
                for sector in sectors:
                    sector_path = Path('definitions', simulation_round, product, sector)

                    output_definitions = {'commit': commit_hash}
                    for definition_name, rows in definitions.items():
                        output_definitions[definition_name] = []
                        for row in filter_rows(rows, simulation_round, product, sector=sector):
                            output_definitions[definition_name].append(
                                filter_row(row, simulation_round, product, sector=sector)
                            )

                    write_json(Path('output', sector_path).with_suffix('.json'), output_definitions)

                    # write model specific patterns
                    for model_path in get_sector_model_paths(definitions, sector_path):
                        write_json(Path('output', model_path).with_suffix('.json'), output_definitions)


if __name__ == '__main__':
    main()
