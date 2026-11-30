/* PRM-001: replay pareado de orçamentos normalizados, um por janela. */
#include <stdio.h>

enum { LOW = 2, HIGH = 8, WINDOWS = 32 };

int main(void)
{
    const char *names[] = {"baixo", "alto", "blocos", "alternado"};
    puts("cenario,politica,trabalho_util,recusas,trocas");
    for (int scenario = 0; scenario < 4; ++scenario) {
        for (int policy = 0; policy < 3; ++policy) {
            int previous_budget = LOW, previous_batch = LOW;
            int work = 0, rejected = 0, switches = 0;
            for (int t = 0; t < WINDOWS; ++t) {
                const int budgets[] = {
                    LOW, HIGH, (t / 8) % 2 ? HIGH : LOW, t % 2 ? HIGH : LOW
                };
                int budget = budgets[scenario];
                int batch = policy == 0 ? LOW : policy == 1 ? HIGH : previous_budget;
                if (batch <= budget)
                    work += batch;
                else
                    ++rejected;
                if (t > 0 && batch != previous_batch)
                    ++switches;
                previous_budget = budget;
                previous_batch = batch;
            }
            const char *policies[] = {"fixa_2", "fixa_8", "atrasada"};
            printf("%s,%s,%d,%d,%d\n", names[scenario], policies[policy],
                   work, rejected, switches);
        }
    }
    return 0;
}
