import math, time
import random
import copy

# Define uma semente fixa para que os sorteios aleatórios sejam reproduzíveis
random.seed(42)

# Define o grupo
GRUPO = "alissonC-gabrielG-yasminB"

# Define o arquivo a ser lido
ARQ_INSTANCIA = "cvrp_instancia_A.txt"

# Define o tempo limite, em segundos, que o código deverá rodar
TEMPO_LIMITE = 60

# Usa-se o time.monotonic(), no lugar do time.time(), para evitar que atualizações no horário do sistema (como updates NTP) interfiram no programa
inicio = time.monotonic()

# =================== INICIO FUNÇÕES QUE NÃO FIZ (apenas auxiliares) ===================

def ler_instancia(arquivo):
    # Inicializa o dicionário que guardará coordenadas, demandas e matriz de distâncias
    inst = {"coord": {}, "demanda": {}, "d": []}
    secao = None
    # Lê o arquivo linha por linha ignorando comentários (#) e espaços extras
    for linha in open(arquivo, encoding="utf-8"):
        linha = linha.split("#")[0].strip()
        if not linha:
            continue
        p = linha.split()
        chave = p[0].upper()
        # Lê os metadados gerais da instância (cabeçalho)
        if chave in ("NOME", "DIMENSAO", "CAPACIDADE", "VEICULOS", "DEPOSITO"):
            inst[chave.lower()] = p[1] if chave == "NOME" else int(p[1])
            secao = None
        # Identifica em qual bloco de dados o arquivo está no momento
        elif chave in ("PONTOS", "MATRIZ"):
            secao = chave
        elif chave == "FIM":
            break
        # Lê o ID do ponto, coordenadas (x, y) e a demanda q
        elif secao == "PONTOS":
            i, x, y, q = map(int, p[:4])
            inst["coord"][i] = (x, y)
            inst["demanda"][i] = q
        # Lê cada linha da matriz de distâncias/custos entre os pontos
        elif secao == "MATRIZ":
            inst["d"].append([int(v) for v in p])
    return inst

def custo_rota(r, d):
    # Soma as distâncias entre cada par de nós consecutivos de uma única rota
    return sum(d[r[k]][r[k + 1]] for k in range(len(r) - 1))

def custo_total(rotas: list[list], d: list[list]) -> int:
    # Soma o custo de todas as rotas da solução
    return sum(custo_rota(r, d) for r in rotas)

def gravar_solucao(arquivo, grupo, inst, rotas):
    # Calcula o custo final e escreve o resultado formatado no arquivo de saída
    total = sum(custo_rota(r, inst["d"]) for r in rotas)
    with open(arquivo, "w", encoding="utf-8") as f:
        f.write(f"GRUPO {grupo}\nINSTANCIA {inst['nome']}\nCUSTO {total}\n")
        for r in rotas:
            f.write("ROTA " + " ".join(map(str, r)) + "\n")
    return total

# =================== FIM FUNÇÕES QUE NÃO FIZ ===================

def clarke_wright(inst: dict):
    # Heurística construtiva de Clarke & Wright (Savings) para gerar a solução inicial
    d = inst["d"]
    dim = inst["dimensao"]
    dep = inst["deposito"]
    rotas = []
    cargas = []
    # Mapeia em qual índice de rota cada cliente está alocado no momento
    rota_cliente = [-1] * dim

    # Passo 1: Cria uma rota individual [c] para cada cliente (excluindo o depósito)
    for c in range(dim):
        if c == dep:
            continue
        rota_cliente[c] = len(rotas)
        rotas.append([c])
        cargas.append(inst["demanda"][c])

    # Passo 2: Calcula a economia (saving) de unir cada par de clientes (i, j) na mesma rota
    economias = []
    for i in range(dim - 1):
        if i == dep:
            continue
        for j in range(i + 1, dim):
            if j == dep:
                continue
            econ = d[dep][i] + d[dep][j] - d[i][j]
            economias.append((i, j, econ))

    # Passo 3: Ordena as economias da maior para a menor
    economias.sort(key=lambda x: x[2], reverse=True)

    # Passo 4: Tenta fundir rotas seguindo as maiores economias
    for i, j, econ in economias:
        r1 = rota_cliente[i]
        r2 = rota_cliente[j]

        # Ignora se os clientes já pertencem à mesma rota
        if r1 == r2:
            continue

        # Ignora se a fusão ultrapassar a capacidade máxima do veículo
        nova_carga = cargas[r1] + cargas[r2]
        if nova_carga > inst["capacidade"]:
            continue

        rotaA = rotas[r1]
        rotaB = rotas[r2]
        nova_rota = None

        # Verifica se i e j estão nas extremidades das rotas e ajusta a orientação para conectá-los
        if rotaA[-1] == i and rotaB[0] == j:
            nova_rota = rotaA + rotaB
        elif rotaB[-1] == j and rotaA[0] == i:
            nova_rota = rotaB + rotaA
        elif rotaA[0] == i and rotaB[0] == j:
            nova_rota = rotaA[::-1] + rotaB
        elif rotaA[-1] == i and rotaB[-1] == j:
            nova_rota = rotaA + rotaB[::-1]

        # Se a fusão for válida, atualiza a rota r1, a carga, o mapeamento dos clientes e esvazia r2
        if nova_rota is not None:
            rotas[r1] = nova_rota
            cargas[r1] = nova_carga

            for cliente in rotaB:
                rota_cliente[cliente] = r1

            rotas[r2] = []
            cargas[r2] = 0

    # Passo 5: Adiciona o depósito no início e no fim de cada rota ativa e filtra rotas vazias
    rotas_finais = [[dep] + r + [dep] for r in rotas if len(r) > 0]
    return rotas_finais, [carga for carga in cargas if carga > 0]

def reduzir_rotas(rotas: list[list], cargas: list, inst: dict):
    # Garante que o número de rotas não ultrapasse o limite da frota (inst["veiculos"])
    K = inst["veiculos"]
    Q = inst["capacidade"]
    d = inst["d"]
    demandas = inst["demanda"]
    dep = inst.get("deposito", 0)

    tentativas_max = 200
    tentativa = 0

    while len(rotas) > K and tentativa < tentativas_max:
        tentativa += 1

        # 1. Escolhe a rota com a menor carga total para tentar esvaziá-la
        idx_menor = min(range(len(rotas)), key=lambda idx: cargas[idx])
        rota_alvo = rotas[idx_menor]
        clientes_para_mover = rota_alvo[1:-1]

        # Ordena os clientes do maior para o menor (Best-Fit Decreasing)
        clientes_para_mover.sort(key=lambda c: demandas[c], reverse=True)

        rotas.pop(idx_menor)
        cargas.pop(idx_menor)

        sobraram = []

        # 2. Tenta inserir cada cliente da rota removida na melhor posição das rotas restantes
        for cliente in clientes_para_mover:
            q_cli = demandas[cliente]
            melhor_rota = None
            melhor_pos = None
            menor_acrescimo = float("inf")

            for j in range(len(rotas)):
                if cargas[j] + q_cli <= Q:
                    for pos in range(1, len(rotas[j])):
                        ant = rotas[j][pos - 1]
                        prox = rotas[j][pos]
                        acrescimo = (d[ant][cliente] + d[cliente][prox]) - d[ant][prox]
                        if acrescimo < menor_acrescimo:
                            menor_acrescimo = acrescimo
                            melhor_rota = j
                            melhor_pos = pos

            if melhor_rota is not None:
                rotas[melhor_rota].insert(melhor_pos, cliente)
                cargas[melhor_rota] += q_cli
            else:
                sobraram.append(cliente)

        # 3. Cenário de risco: se sobraram clientes porque a folga está fragmentada entre rotas
        if sobraram:
            # Recria uma rota para os clientes que sobraram
            nova_rota = [dep] + sobraram + [dep]
            nova_carga = sum(demandas[c] for c in sobraram)
            rotas.append(nova_rota)
            cargas.append(nova_carga)

            # Tenta trocar 1 cliente pesado que sobrou por 1 cliente mais leve de outra rota
            # (isso abre espaço para o próximo ciclo conseguir esvaziar a rota)
            trocou = False
            idx_sobra = len(rotas) - 1
            for k in range(1, len(rotas[idx_sobra]) - 1):
                cli_pesado = rotas[idx_sobra][k]
                q_pesado = demandas[cli_pesado]

                for j in range(len(rotas) - 1):
                    for l in range(1, len(rotas[j]) - 1):
                        cli_leve = rotas[j][l]
                        q_leve = demandas[cli_leve]

                        # Busca trocar um cliente maior da sobra por um menor de outra rota
                        if q_leve < q_pesado:
                            nova_c_j = cargas[j] - q_leve + q_pesado
                            nova_c_sobra = cargas[idx_sobra] - q_pesado + q_leve
                            if nova_c_j <= Q and nova_c_sobra <= Q:
                                rotas[j][l] = cli_pesado
                                rotas[idx_sobra][k] = cli_leve
                                cargas[j] = nova_c_j
                                cargas[idx_sobra] = nova_c_sobra
                                trocou = True
                                break
                    if trocou:
                        break
                if trocou:
                    break

            # Se nem troca direta funcionou, faz uma perturbação aleatória para reacomodar cargas
            if not trocou:
                aleatorizar(rotas, cargas, inst, trocas=5)

def two_opt(rotas: list, inst: dict):
    # Busca local intra-rota: remove cruzamentos invertendo segmentos dentro de uma mesma rota
    d = inst["d"]
    for rota in rotas:

        melhorou = True
        tamanho = len(rota)
        # Continua tentando melhorar a rota atual enquanto houver ganhos
        while melhorou:
            melhorou = False
            # Testa todos os pares de arestas não adjacentes (i, i+1) e (j, j+1)
            for i in range(0, tamanho - 3):
                for j in range(i + 2, tamanho - 1):
                    custo_antigo = d[rota[i]][rota[i + 1]] + d[rota[j]][rota[j + 1]]
                    custo_novo = d[rota[i]][rota[j]] + d[rota[i + 1]][rota[j + 1]]
                    # Se reconectar cruzando reduzir a distância, inverte o trecho entre i+1 e j
                    if custo_novo < custo_antigo:
                        rota[i + 1 : j + 1] = rota[i + 1 : j + 1][::-1]
                        melhorou = True


def realoc(rotas: list[list], cargas: list, inst: dict) -> bool:
    # Busca local inter-rotas (Relocate): tenta mover 1 cliente para outra rota
    d = inst["d"]
    Q = inst["capacidade"]
    demandas = inst["demanda"]

    # Percorre cada rota i e cada cliente interno k (ignorando os depósitos nas pontas)
    for i in range(len(rotas)):
        for k in range(1, len(rotas[i]) - 1):
            clienteA = rotas[i][k]
            qA = demandas[clienteA]
            ant_A = rotas[i][k - 1]
            prox_A = rotas[i][k + 1]

            # Calcula quanto de distância se economiza ao retirar clienteA da rota i
            economia_remocao = (d[ant_A][clienteA] + d[clienteA][prox_A]) - d[ant_A][
                prox_A
            ]

            # Testa inserir clienteA em outra rota j
            for j in range(len(rotas)):
                if i == j:
                    continue
                # Verifica se a rota destino j comporta a demanda de clienteA
                if qA + cargas[j] > Q:
                    continue

                menor_gasto_ins = float("inf")
                melhor_pos = None

                # Procura a aresta (ant_B, prox_B) na rota j onde a inserção custa menos
                for l in range(0, len(rotas[j]) - 1):
                    ant_B = rotas[j][l]
                    prox_B = rotas[j][l + 1]
                    gasto_ins = (d[ant_B][clienteA] + d[clienteA][prox_B]) - d[ant_B][
                        prox_B
                    ]

                    if gasto_ins < menor_gasto_ins:
                        menor_gasto_ins = gasto_ins
                        melhor_pos = l + 1

                # Calcula o ganho real da movimentação
                economia_liquida = economia_remocao - menor_gasto_ins

                # Se houver melhoria (First Improvement), efetiva a realocação e atualiza cargas
                if economia_liquida > 0:
                    rotas[j].insert(melhor_pos, clienteA)
                    rotas[i].pop(k)
                    cargas[i] -= qA
                    cargas[j] += qA

                    # Se a rota de origem ficou só com [0, 0], remove a rota vazia
                    if len(rotas[i]) == 2:
                        rotas.pop(i)
                        cargas.pop(i)

                    return True

    return False

def swap(rotas: list[list], cargas: list, inst: dict) -> bool:
    # Busca local inter-rotas (Swap): tenta trocar dois clientes de rotas diferentes
    d = inst["d"]
    Q = inst["capacidade"]
    demandas = inst["demanda"]

    # Seleciona pares de rotas distintas (i, j)
    for i in range(len(rotas) - 1):
        for j in range(i + 1, len(rotas)):
            # Seleciona um cliente k na rota i e seus vizinhos
            for k in range(1, len(rotas[i]) - 1):
                clienteA = rotas[i][k]
                prevA = rotas[i][k - 1]
                posA = rotas[i][k + 1]
                # Seleciona um cliente l na rota j e seus vizinhos
                for l in range(1, len(rotas[j]) - 1):
                    clienteB = rotas[j][l]
                    prevB = rotas[j][l - 1]
                    posB = rotas[j][l + 1]

                    # Calcula as novas cargas caso clienteA e clienteB troquem de lugar
                    nova_carga_i = cargas[i] - demandas[clienteA] + demandas[clienteB]
                    nova_carga_j = cargas[j] - demandas[clienteB] + demandas[clienteA]

                    # Verifica se ambas as rotas continuam dentro do limite de capacidade Q
                    if nova_carga_i <= Q and nova_carga_j <= Q:
                        custo_antigo_i = d[prevA][clienteA] + d[clienteA][posA]
                        custo_antigo_j = d[prevB][clienteB] + d[clienteB][posB]

                        custo_novo_i = d[prevA][clienteB] + d[clienteB][posA]
                        custo_novo_j = d[prevB][clienteA] + d[clienteA][posB]

                        # Calcula a economia total obtida com a troca
                        economia = (custo_antigo_i - custo_novo_i) + (
                            custo_antigo_j - custo_novo_j
                        )

                        # Se reduzir o custo total, aplica a troca e atualiza as cargas
                        if economia > 0:
                            rotas[i][k] = clienteB
                            rotas[j][l] = clienteA

                            cargas[i] = nova_carga_i
                            cargas[j] = nova_carga_j

                            return True

    return False

def busca_local(rotas: list, cargas: list, inst: dict):
    # Orquestra as vizinhanças (estilo VND - Descida em Vizinhança Variável) até atingir um ótimo local em todas elas
    while True:
        # Primeiro otimiza internamente cada rota
        two_opt(rotas, inst)
        # Tenta realocar clientes entre rotas; se melhorar, reinicia o ciclo
        if realoc(rotas, cargas, inst):
            continue
        # Tenta trocar clientes entre rotas; se melhorar, reinicia o ciclo
        if swap(rotas, cargas, inst):
            continue
        # Encerra quando nenhuma vizinhança consegue mais melhorar a solução
        break

def aleatorizar(rotas: list[list], cargas: list, inst: dict, trocas: int = 3):
    # Perturbação (Shake): faz trocas aleatórias válidas para escapar de ótimos locais
    demandas = inst["demanda"]
    Q = inst["capacidade"]

    for _ in range(trocas):
        qtd_rotas = len(rotas)
        if qtd_rotas <= 1:
            return False

        # Sorteia duas rotas diferentes
        idx_1, idx_2 = random.sample(range(qtd_rotas), 2)
        rota_a = rotas[idx_1]
        rota_b = rotas[idx_2]

        # Ignora se alguma das rotas sorteadas não tiver clientes suficientes
        if len(rota_a) <= 2 or len(rota_b) <= 2:
            continue

        # Sorteia um cliente aleatório de cada rota (excluindo o depósito 0)
        i = random.randint(1, len(rota_a) - 2)
        j = random.randint(1, len(rota_b) - 2)

        clienteA = rota_a[i]
        clienteB = rota_b[j]

        nova_carga_i = cargas[idx_1] - demandas[clienteA] + demandas[clienteB]
        nova_carga_j = cargas[idx_2] - demandas[clienteB] + demandas[clienteA]

        # Realiza a troca se respeitar a capacidade, mesmo que piore o custo temporariamente
        if nova_carga_i <= Q and nova_carga_j <= Q:
            rota_a[i] = clienteB
            rota_b[j] = clienteA

            cargas[idx_1] = nova_carga_i
            cargas[idx_2] = nova_carga_j

    return True


# ==================== FLUXO PRINCIPAL DE EXECUÇÃO ====================
inst_infos = ler_instancia(ARQ_INSTANCIA)
ARQ_SAIDA = f"solucao_{inst_infos['nome']}_{GRUPO}.txt"
K = inst_infos["veiculos"]

rotas, cargas = clarke_wright(inst_infos)

# Garante que a solução inicial respeite o limite máximo de K veículos antes de otimizar
if len(rotas) > K:
    reduzir_rotas(rotas, cargas, inst_infos)

busca_local(rotas, cargas, inst_infos)

d = inst_infos["d"]
custo_atual = custo_total(rotas, d)

while time.monotonic() - inicio < TEMPO_LIMITE - 2:
    novas_rotas = copy.deepcopy(rotas)
    novas_cargas = copy.deepcopy(cargas)

    if aleatorizar(novas_rotas, novas_cargas, inst_infos):
        busca_local(novas_rotas, novas_cargas, inst_infos)

        # Caso haja excesso de rotas (na solução base ou após perturbação), força a compactação
        if len(novas_rotas) > K:
            reduzir_rotas(novas_rotas, novas_cargas, inst_infos)
            busca_local(novas_rotas, novas_cargas, inst_infos)

        custo_novo = custo_total(novas_rotas, d)

        # Prioridade 1: reduzir número de rotas se ainda estiver acima de K
        # Prioridade 2: estando dentro do limite K, aceitar qualquer redução de custo
        if len(novas_rotas) < len(rotas) and len(rotas) > K:
            rotas = novas_rotas
            cargas = novas_cargas
            custo_atual = custo_novo
            print(f"Frota reduzida: {custo_atual} | Rotas: {len(rotas)}/{K}")
        elif len(novas_rotas) <= K and (custo_novo < custo_atual or len(rotas) > K):
            rotas = novas_rotas
            cargas = novas_cargas
            custo_atual = custo_novo
            print(f"Novo melhor: {custo_atual} | Rotas: {len(rotas)}/{K}")

print(f"O programa rodou em {time.monotonic() - inicio:.2f} segundos")
print(f"O arquivo de saída foi gerado em: {ARQ_SAIDA}")
gravar_solucao(ARQ_SAIDA, GRUPO, inst_infos, rotas)