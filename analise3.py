import pandas as pd
from scipy.stats import spearmanr
import matplotlib.pyplot as plt
import seaborn as sns

print("Carregando o dataset de PRs...")
df = pd.read_csv('dataset_prs_lab03_completo.csv')


df['State_Numeric'] = df['State'].apply(lambda x: 1 if x == 'MERGED' else 0)


df['Total_Lines_Changed'] = df['Additions'] + df['Deletions']

metrics = [
    'Changed_Files', 'Total_Lines_Changed', 'Additions', 'Deletions', 
    'Analysis_Time_Hours',                                           
    'Body_Length',                                                   
    'Participants', 'Comments'                                        
]


print("\n" + "="*50)
print("  VALORES MEDIANOS (SUMARIZAÇÃO DOS DADOS)")
print("="*50)
medians_df = df.groupby('State')[metrics].median().T
print(medians_df)
print("\n(Use estes valores para embasar as discussões das RQ1 a RQ4)")


def calculate_spearman(col_x, col_y):
    correlation, p_value = spearmanr(df[col_x], df[col_y])
    return correlation, p_value

print("\n" + "="*50)
print("  DIMENSÃO A: FEEDBACK FINAL (STATUS DO PR)")
print("="*50)
print("Correlação entre as métricas e o Status (1 = MERGED, 0 = CLOSED)")

for metric in metrics:
    corr, p = calculate_spearman(metric, 'State_Numeric')
    print(f"{metric:<20} | Correlação: {corr:>7.4f} | p-value: {p:.4e}")

print("\n" + "="*50)
print("  DIMENSÃO B: NÚMERO DE REVISÕES (REVIEWS COUNT)")
print("="*50)
print("Correlação entre as métricas e o Total de Revisões (Reviews_Count)")

for metric in metrics:
    corr, p = calculate_spearman(metric, 'Reviews_Count')
    print(f"{metric:<20} | Correlação: {corr:>7.4f} | p-value: {p:.4e}")


print("\nGerando gráfico de Matriz de Correlação (heatmap.png)...")
cols_to_plot = ['State_Numeric', 'Reviews_Count'] + metrics
corr_matrix = df[cols_to_plot].corr(method='spearman')

plt.figure(figsize=(12, 10))
sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', fmt=".2f", linewidths=0.5)
plt.title("Matriz de Correlação de Spearman - Atividade de Code Review")
plt.tight_layout()
plt.savefig("heatmap.png")
print("Gráfico salvo com sucesso!")