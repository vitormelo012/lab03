import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

sns.set_theme(style="whitegrid")

df = pd.read_csv("dataset_prs_lab03_completo.csv")

df.columns = df.columns.str.strip()

if 'Total_Lines_Changed' not in df.columns:
    if 'Additions' in df.columns and 'Deletions' in df.columns:
        df['Total_Lines_Changed'] = df['Additions'] + df['Deletions']
    else:
        print("Erro: Estas são as colunas que eu achei no CSV:", df.columns.tolist())
        raise KeyError("As colunas 'Additions' e 'Deletions' não foram encontradas para calcular o tamanho.")

def plot_boxplot(y_col, title, filename, log_scale=False):
    plt.figure(figsize=(8, 5))
    ax = sns.boxplot(x="State", y=y_col, data=df, palette="Set2", showfliers=False)
    plt.title(title, fontsize=14)
    plt.xlabel("Status do Pull Request", fontsize=12)
    plt.ylabel(y_col, fontsize=12)
    
    if log_scale:
        ax.set_yscale("log")
        plt.ylabel(f"{y_col} (Escala Log)")
        
    plt.tight_layout()
    plt.savefig(filename, dpi=300)
    plt.close()
    print(f"Gráfico {filename} gerado com sucesso!")

try:
    plot_boxplot("Total_Lines_Changed", "RQ1: Tamanho do PR vs Status Final", "grafico_rq1.png", log_scale=True)
    plot_boxplot("Analysis_Time_Hours", "RQ2: Tempo de Análise vs Status Final", "grafico_rq2.png", log_scale=True)
    plot_boxplot("Body_Length", "RQ3: Tamanho da Descrição vs Status Final", "grafico_rq3.png", log_scale=True)
    plot_boxplot("Comments", "RQ4: Número de Comentários vs Status Final", "grafico_rq4.png")
except ValueError as e:
    print(f"\nOops! Ainda há um problema de nome de coluna. Detalhe do erro: {e}")
    print("Colunas disponíveis no seu CSV:", df.columns.tolist())