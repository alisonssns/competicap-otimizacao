"""Gera instancias CVRP no formato de texto usado pelo projeto."""

import argparse
import math
import random
from pathlib import Path


def _empacotar_demandas(demandas, capacidade):
    """Conta os veiculos usados por First Fit Decreasing."""
    cargas = []
    for demanda in sorted(demandas, reverse=True):
        for i, carga in enumerate(cargas):
            if carga + demanda <= capacidade:
                cargas[i] += demanda
                break
        else:
            cargas.append(demanda)
    return len(cargas)


def gerar_instancia(
    clientes=50,
    capacidade=100,
    demanda_min=1,
    demanda_max=30,
    veiculos=None,
    coordenada_min=0,
    coordenada_max=100,
    distribuicao="uniforme",
    clusters=4,
    dispersao=10,
    deposito_x=None,
    deposito_y=None,
    seed=42,
):
    """Retorna o texto de uma instancia CVRP valida para o leitor do projeto."""
    if clientes < 1:
        raise ValueError("clientes deve ser pelo menos 1")
    if capacidade < 1:
        raise ValueError("capacidade deve ser positiva")
    if demanda_min < 1 or demanda_max < demanda_min:
        raise ValueError("use 1 <= demanda-min <= demanda-max")
    if demanda_max > capacidade:
        raise ValueError("demanda-max nao pode exceder a capacidade")
    if coordenada_max < coordenada_min:
        raise ValueError("coordenada-max deve ser >= coordenada-min")
    if distribuicao not in ("uniforme", "clusters"):
        raise ValueError("distribuicao deve ser 'uniforme' ou 'clusters'")
    if clusters < 1:
        raise ValueError("clusters deve ser pelo menos 1")
    if dispersao < 0:
        raise ValueError("dispersao nao pode ser negativa")
    if veiculos is not None and veiculos < 1:
        raise ValueError("veiculos deve ser pelo menos 1")

    rng = random.Random(seed)
    largura = coordenada_max - coordenada_min
    centro = (coordenada_min + coordenada_max) / 2
    deposito_x = centro if deposito_x is None else deposito_x
    deposito_y = centro if deposito_y is None else deposito_y
    if not (coordenada_min <= deposito_x <= coordenada_max):
        raise ValueError("deposito-x deve estar dentro do intervalo das coordenadas")
    if not (coordenada_min <= deposito_y <= coordenada_max):
        raise ValueError("deposito-y deve estar dentro do intervalo das coordenadas")

    if distribuicao == "clusters":
        centros = [
            (rng.uniform(coordenada_min, coordenada_max),
             rng.uniform(coordenada_min, coordenada_max))
            for _ in range(clusters)
        ]
        pontos = []
        for _ in range(clientes):
            cx, cy = rng.choice(centros)
            x = round(min(coordenada_max, max(coordenada_min, rng.gauss(cx, dispersao))))
            y = round(min(coordenada_max, max(coordenada_min, rng.gauss(cy, dispersao))))
            pontos.append((x, y))
    else:
        pontos = [
            (rng.randint(coordenada_min, coordenada_max),
             rng.randint(coordenada_min, coordenada_max))
            for _ in range(clientes)
        ]

    pontos.insert(0, (round(deposito_x), round(deposito_y)))

    demandas_clientes = None
    if veiculos is None:
        demandas_clientes = [
            rng.randint(demanda_min, demanda_max) for _ in range(clientes)
        ]
        veiculos = _empacotar_demandas(demandas_clientes, capacidade)
    else:
        if clientes * demanda_min > veiculos * capacidade:
            raise ValueError("a demanda minima total excede a capacidade da frota")
        for _ in range(10000):
            candidatas = [
                rng.randint(demanda_min, demanda_max) for _ in range(clientes)
            ]
            if _empacotar_demandas(candidatas, capacidade) <= veiculos:
                demandas_clientes = candidatas
                break
        if demandas_clientes is None:
            raise ValueError(
                "nao foi possivel gerar demandas que caibam na frota; "
                "aumente veiculos/capacidade ou reduza o intervalo de demandas"
            )

    demandas = [0] + demandas_clientes
    dimensao = clientes + 1
    nome = f"cvrp-n{dimensao}-Q{capacidade}"

    matriz = []
    for x1, y1 in pontos:
        linha = []
        for x2, y2 in pontos:
            distancia = math.hypot(x1 - x2, y1 - y2)
            linha.append(math.floor(distancia + 0.5))
        matriz.append(linha)

    linhas = [
        "# Instancia CVRP gerada por gerar_dataset_cvrp.py",
        f"NOME {nome}",
        f"DIMENSAO {dimensao}",
        f"CAPACIDADE {capacidade}",
        f"VEICULOS {veiculos}",
        "DEPOSITO 0",
        "PONTOS",
    ]
    linhas.extend(
        f"{i} {x} {y} {demandas[i]}"
        for i, (x, y) in enumerate(pontos)
    )
    linhas.append("MATRIZ")
    linhas.extend(" ".join(map(str, linha)) for linha in matriz)
    linhas.append("FIM")
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(
        description="Gera uma instancia CVRP compativel com solucao.py."
    )
    parser.add_argument("--clientes", type=int, default=50, help="numero de clientes")
    parser.add_argument("--capacidade", type=int, default=100, help="capacidade por veiculo")
    parser.add_argument("--veiculos", type=int, help="frota maxima; se omitido, calcula")
    parser.add_argument("--demanda-min", type=int, default=1)
    parser.add_argument("--demanda-max", type=int, default=30)
    parser.add_argument("--coordenada-min", type=int, default=0)
    parser.add_argument("--coordenada-max", type=int, default=100)
    parser.add_argument(
        "--distribuicao", choices=("uniforme", "clusters"), default="uniforme"
    )
    parser.add_argument("--clusters", type=int, default=4, help="quantidade de clusters")
    parser.add_argument("--dispersao", type=float, default=10, help="dispersao dos clusters")
    parser.add_argument("--deposito-x", type=float)
    parser.add_argument("--deposito-y", type=float)
    parser.add_argument("--seed", type=int, default=42, help="semente aleatoria")
    parser.add_argument("--saida", type=Path, default=Path("dataset_cvrp.txt"))
    args = parser.parse_args()

    try:
        conteudo = gerar_instancia(
            clientes=120,
            capacidade=130,
            demanda_min=10,
            demanda_max=30,
            dispersao=20,
            coordenada_min=20,
        )
    except ValueError as erro:
        parser.error(str(erro))

    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(conteudo, encoding="utf-8")
    print(f"Instancia gravada em: {args.saida}")


if __name__ == "__main__":
    main()
