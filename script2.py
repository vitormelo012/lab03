import requests
import time
import csv
import os
from datetime import datetime

GITHUB_TOKEN = ''
HEADERS = {"Authorization": f"Bearer {GITHUB_TOKEN}"}
URL = "https://api.github.com/graphql"

# Quantidade de repositórios a buscar
MAX_REPOS = 200

QUERY_REPOS = """
query($cursor: String) {
  search(query: "stars:>1000 sort:stars-desc", type: REPOSITORY, first: 50, after: $cursor) {
    pageInfo {
      hasNextPage
      endCursor
    }
    nodes {
      ... on Repository {
        nameWithOwner
        primaryLanguage {
          name
        }
        pullRequests(states: [CLOSED, MERGED]) {
          totalCount
        }
      }
    }
  }
}
"""

QUERY_PRS = """
query($repoOwner: String!, $repoName: String!, $cursor: String) {
  repository(owner: $repoOwner, name: $repoName) {
    pullRequests(states: [CLOSED, MERGED], first: 50, after: $cursor, orderBy: {field: CREATED_AT, direction: DESC}) {
      pageInfo {
        hasNextPage
        endCursor
      }
      nodes {
        number
        state
        createdAt
        closedAt
        mergedAt
        bodyText
        additions
        deletions
        changedFiles
        participants {
          totalCount
        }
        comments {
          totalCount
        }
        reviews {
          totalCount
        }
      }
    }
  }
}
"""

def run_query(query, variables):
    """Executa a query GraphQL com tratamento de erros, retentativas e controle de Rate Limit."""
    max_retries = 5
    for attempt in range(max_retries):
        try:
            request = requests.post(URL, json={'query': query, 'variables': variables}, headers=HEADERS)
            
            if request.status_code == 200:
                response_json = request.json()
                if "errors" in response_json:
                    if any("RATE_LIMITED" in str(e) for e in response_json["errors"]):
                        print("Limite da API atingido. Dormindo por 60 segundos...")
                        time.sleep(60)
                        continue
                return response_json
            elif request.status_code in [403, 429]:
                print(f"Rate limit primário/secundário (HTTP {request.status_code}). Dormindo por 60 segundos...")
                time.sleep(60)
            elif request.status_code == 502:
                print(f"Erro 502 (Bad Gateway). Tentativa {attempt + 1}. Aguardando...")
                time.sleep(10)
            else:
                raise Exception(f"Query falhou: {request.status_code}. {request.text}")
        except requests.exceptions.ConnectionError:
            print(f"Erro de conexão. Tentativa {attempt + 1}. Aguardando...")
            time.sleep(10)
            
    raise Exception("Falha após múltiplas tentativas. Tente novamente mais tarde.")

def calculate_hours_difference(start_date_str, end_date_str):
    """Calcula a diferença em horas entre duas datas no formato ISO 8601."""
    if not start_date_str or not end_date_str:
        return 0
    start_date = datetime.strptime(start_date_str, "%Y-%m-%dT%H:%M:%SZ")
    end_date = datetime.strptime(end_date_str, "%Y-%m-%dT%H:%M:%SZ")
    diff = end_date - start_date
    return diff.total_seconds() / 3600

def main():
    print("Iniciando a coleta de repositórios...")
    repos = []
    has_next_page = True
    cursor = None

    while len(repos) < MAX_REPOS and has_next_page:
        variables = {"cursor": cursor}
        result = run_query(QUERY_REPOS, variables)
        
        data = result.get('data', {}).get('search', {})
        if not data:
            print("Erro ao buscar repositórios. Abortando.")
            break
            
        for node in data.get('nodes', []):
            if not node: continue
            
            if not node.get('primaryLanguage'):
                continue
            
            if node['pullRequests']['totalCount'] >= 100:
                repos.append(node['nameWithOwner'])
                if len(repos) >= MAX_REPOS:
                    break
        
        has_next_page = data.get('pageInfo', {}).get('hasNextPage', False)
        cursor = data.get('pageInfo', {}).get('endCursor', None)

    print(f"\nTotal de repositórios na lista: {len(repos)}")

    csv_filename = "dataset_prs_lab03_completo.csv"
    repos_concluidos = set()

    if os.path.exists(csv_filename):
        print(f"\nArquivo {csv_filename} encontrado! Verificando progresso...")
        with open(csv_filename, mode='r', encoding='utf-8') as file:
            reader = csv.reader(file)
            
            try:
                next(reader)
            except StopIteration:
                pass
                
            for row in reader:
                if row and len(row) > 0:
                    repos_concluidos.add(row[0]) 
        print(f"{len(repos_concluidos)} repositórios já têm dados coletados e serão ignorados nesta execução.")

    file_mode = 'a' if os.path.exists(csv_filename) else 'w'

    # 3. Coleta de PRs
    with open(csv_filename, mode=file_mode, newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
    
        if file_mode == 'w':
            writer.writerow([
                "Repository", "PR_Number", "State", "Created_At", "Closed_At", 
                "Analysis_Time_Hours", "Reviews_Count", "Body_Length", 
                "Changed_Files", "Additions", "Deletions", "Participants", "Comments"
            ])

        for repo in repos:
         
            if repo in repos_concluidos:
                continue

            print(f"\nColetando PRs de: {repo}")
            owner, name = repo.split('/')
            
            pr_cursor = None
            pr_has_next_page = True
            collected_prs_for_repo = 0

            while pr_has_next_page:
                variables = {"repoOwner": owner, "repoName": name, "cursor": pr_cursor}
                try:
                    result = run_query(QUERY_PRS, variables)
                    
                    if not result or 'data' not in result or not result['data']['repository']:
                        break
                        
                    pr_data = result['data']['repository']['pullRequests']
                    
                    for pr in pr_data.get('nodes', []):
                        if not pr: continue
                        
                        reviews_count = pr['reviews']['totalCount']
                        if reviews_count < 1:
                            continue
                        
           
                        end_date_str = pr['mergedAt'] if pr['mergedAt'] else pr['closedAt']
                        analysis_time_hours = calculate_hours_difference(pr['createdAt'], end_date_str)
                        
                        if analysis_time_hours < 1:
                            continue
                        
                        body_length = len(pr['bodyText']) if pr['bodyText'] else 0
                        changed_files = pr['changedFiles']
                        additions = pr['additions']
                        deletions = pr['deletions']
                        participants = pr['participants']['totalCount']
                        comments = pr['comments']['totalCount']
                        
                        writer.writerow([
                            repo, pr['number'], pr['state'], pr['createdAt'], end_date_str,
                            round(analysis_time_hours, 2), reviews_count, body_length,
                            changed_files, additions, deletions, participants, comments
                        ])
                        collected_prs_for_repo += 1
                    
                    pr_has_next_page = pr_data.get('pageInfo', {}).get('hasNextPage', False)
                    pr_cursor = pr_data.get('pageInfo', {}).get('endCursor', None)
                    
                except Exception as e:
                    print(f"Erro ao processar repositório {repo}: {e}. Pulando para o próximo.")
                    break 
                
            print(f"  -> {collected_prs_for_repo} PRs válidos coletados neste repositório.")

    print(f"\nColeta finalizada! Dados salvos em {csv_filename}")

if __name__ == "__main__":
    main()
    