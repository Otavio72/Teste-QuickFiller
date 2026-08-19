# PROCESSO

## 1. Ferramentas utilizadas

### ChatGPT

Foi utilizada a versão web do ChatGPT como ferramenta de apoio durante o desenvolvimento.

O ChatGPT foi utilizado principalmente para discutir arquitetura, investigar problemas de debugging, sugerir soluções, analisar erros e gerar códigos iniciais ou trechos de implementação a partir das decisões e direcionamentos definidos durante o desenvolvimento.

O fluxo de utilização era baseado na discussão do requisito ou problema. A partir dele, eu ou o ChatGPT sugeríamos uma abordagem inicial e, em seguida, discutíamos como ela poderia ser implementada e quais seriam suas consequências para o projeto. Em alguns momentos eu definia a direção e utilizava a IA para desenvolver a implementação; em outros, a IA sugeria uma abordagem que era analisada, testada e adaptada antes de ser incorporada ao projeto.

As soluções sugeridas pela IA não eram consideradas automaticamente como definitivas. O código era executado e testado durante o desenvolvimento, e as decisões finais sobre implementação e escopo eram tomadas de acordo com os requisitos do desafio, os resultados dos testes e o prazo disponível.

## 2. Uso de IA durante o desenvolvimento

A IA foi utilizada como uma espécie de co-programador durante o desenvolvimento, auxiliando principalmente em decisões estruturais, debugging, investigação de problemas e criação de pequenas ferramentas e trechos de código utilizados para testes.

A participação da IA acontecia de forma iterativa. A partir de um requisito ou problema, eram discutidas possíveis abordagens e, depois, as soluções eram implementadas e testadas no projeto.

A direção principal do desenvolvimento e as decisões finais permaneceram sob minha responsabilidade. Em diversos momentos, a IA sugeriu soluções mais complexas ou abrangentes do que o necessário para o escopo e o prazo do desafio. Nessas situações, eu avaliava a proposta e direcionava a implementação para uma alternativa mais simples e adequada ao requisito.

Dessa forma, a IA foi utilizada como ferramenta de apoio para acelerar a implementação e a investigação de problemas, mas as decisões sobre quais soluções seriam utilizadas, quais funcionalidades seriam priorizadas e quais partes seriam deixadas de fora foram tomadas manualmente durante o desenvolvimento.

## 3. Erros e caminhos incorretos da IA

### 3.1. Sistema de pontuação para identificação automática

**O que a IA sugeriu:**
Foi sugerido um sistema de pontuação para a identificação automática dos documentos. A ideia era utilizar mapeamentos de indicadores e contabilizar quantas palavras características de cada tipo apareciam no texto extraído. A pontuação final determinaria se o documento seria encaminhado para `PAYROLL` ou `TIME-CARD`.

**Por que a abordagem não foi adequada:**
A solução era tecnicamente possível, mas adicionava complexidade desnecessária ao projeto. Os indicadores característicos dos dois tipos de documento apresentavam diferenças suficientemente grandes para que uma abordagem mais simples já produzisse uma identificação confiável nos documentos testados.

**Como percebi o problema:**
A abordagem simplificada foi testada repetidamente com os documentos disponíveis e não apresentou casos de classificação incorreta. Os testes indicaram que não havia necessidade prática de utilizar um sistema de pontuação naquele momento.

**O que foi feito depois:**
A abordagem mais simples foi mantida. A decisão foi tomada considerando o objetivo de entregar um MVP funcional dentro do prazo, evitando adicionar uma camada de complexidade que não apresentava benefício proporcional.

### 3.2. Validação incorreta do tipo identificado

**O que a IA sugeriu:**
Em determinado momento, foi sugerida uma condição lógica invertida na validação do tipo de documento. A lógica fazia com que, quando o tipo fosse diferente de `"desconhecido"`, o resultado fosse tratado como se fosse desconhecido.

**Por que estava errado:**
A condição contradizia o próprio objetivo da validação. Se o tipo identificado fosse diferente de `"desconhecido"`, isso significava justamente que um tipo válido havia sido encontrado.

**Como percebi o problema:**
O erro foi identificado analisando diretamente a lógica da condição antes mesmo de considerar o resultado da execução.

**O que foi feito depois:**
A condição foi corrigida manualmente para que um tipo diferente de `"desconhecido"` fosse considerado um resultado válido e encaminhado para o processamento correspondente.

### 3.3. Mapeamentos incompletos

**O que a IA sugeriu:**
Durante a criação de alguns mapeamentos utilizados pelo parser, foram sugeridas entradas com textos truncados ou incompletos em relação aos valores realmente retornados pela extração.

**Por que estava errado:**
Os mapeamentos precisavam corresponder aos padrões efetivamente encontrados nos documentos. Pequenas diferenças nos textos impediam que determinados valores fossem reconhecidos corretamente.

**Como percebi o problema:**
A inconsistência foi identificada durante os testes da funcionalidade. Ao comparar os textos realmente retornados pelo extrator com os valores presentes nos mapeamentos, foi possível perceber que algumas entradas não correspondiam exatamente ao padrão necessário.

**O que foi feito depois:**
Os mapeamentos foram revisados e ajustados manualmente para corresponder aos padrões efetivamente utilizados pelo extrator, após a validação com os documentos de teste.

## 4. O que foi reescrito manualmente

As principais alterações manuais ocorreram nos mapeamentos utilizados pelos parsers, especialmente nos casos em que o texto retornado pela extração não correspondia exatamente aos padrões inicialmente sugeridos pela IA.

### Mapeamentos de meses

Alguns meses apresentavam erros recorrentes na extração. Os mapeamentos inicialmente sugeridos não correspondiam exatamente aos textos produzidos pelo parser.

Para corrigir isso, cada ocorrência foi analisada individualmente e os mapeamentos foram ajustados de acordo com o conteúdo real retornado pelo extrator. Dessa forma, o parser passou a trabalhar com os padrões efetivamente encontrados nos documentos utilizados nos testes.

### Mapeamentos das bases

Também foi necessário construir e revisar manualmente os mapeamentos utilizados para identificar as `bases` dos holerites.

Nesse caso, a solução foi baseada na análise dos documentos de exemplo e dos resultados reais da extração. Cada identificador relevante foi registrado e comparado com o texto retornado pelo extrator, permitindo construir um conjunto de mapeamentos compatível com os diferentes layouts encontrados.

Essas alterações foram feitas manualmente porque os padrões necessários dependiam diretamente dos documentos reais e não poderiam ser definidos apenas a partir de uma regra genérica.

## 5. Três decisões de engenharia

### 5.1. Uso de recortes para focalizar o OCR

**Alternativas consideradas:**
Uma possibilidade seria executar o OCR sobre a página inteira e posteriormente utilizar expressões regulares para localizar todos os dados necessários.

**Escolha:**
Foi escolhida a utilização de recortes de regiões relevantes da página antes da execução do OCR.

**Motivo:**
Eu já havia utilizado essa estratégia em outros projetos e ela permite reduzir a quantidade de informações irrelevantes presentes na imagem. Ao concentrar o OCR apenas na região onde os dados de interesse estão localizados, é possível reduzir ruídos e melhorar a qualidade do reconhecimento para determinados layouts.

### 5.2. Identificação automática do tipo de documento

**Alternativas consideradas:**
Uma alternativa seria utilizar o próprio nome do arquivo enviado pelo usuário para determinar se o documento era um payroll ou um cartão de ponto.

**Escolha:**
Foi implementada uma identificação automática baseada em uma pequena extração inicial do documento e na comparação com indicadores previamente mapeados para cada tipo de documento.

**Motivo:**
O nome do arquivo não é uma informação confiável para determinar o conteúdo real do PDF, pois pode ser alterado pelo usuário ou não seguir um padrão. A análise do conteúdo torna a identificação mais confiável e também permite uma experiência mais conveniente para o usuário.

### 5.3. Cobertura parcial de alguns documentos que exigiam OCR específico

**Alternativas consideradas:**
Uma possibilidade seria desenvolver uma estratégia adicional de OCR específica para determinados layouts, principalmente para recuperar as `bases` dos payrolls que não podiam ser identificadas completamente pela estratégia existente.

**Escolha:**
Foi decidido manter a cobertura parcial desses documentos em vez de implementar uma nova estratégia específica dentro do prazo disponível.

**Motivo:**
Uma solução dedicada exigiria uma nova etapa de desenvolvimento, testes e correção de possíveis problemas específicos do layout. Como o restante do fluxo já estava funcional — incluindo processamento, revisão e exportação — a decisão foi priorizar a entrega de um fluxo completo e estável em vez de aumentar significativamente a complexidade para atingir cobertura total de poucos casos específicos.

## 6. O que quebra primeiro em produção?

O primeiro ponto de atenção em produção é o processamento de documentos que exigem OCR, principalmente quando possuem várias páginas.

Nos testes realizados no Render Free, o OCR apresentou uma redução muito significativa de desempenho em comparação com o ambiente local. Um documento de apenas uma página levou aproximadamente 9 minutos para ser processado no ambiente público, enquanto o mesmo documento levou aproximadamente 9 segundos localmente.

Em documentos maiores, o tempo e o consumo de recursos aumentam ainda mais. Durante os testes com PDFs de várias páginas, houve casos em que o processamento deixou de concluir normalmente e a aplicação passou a retornar `Transcrição não encontrada`.

Como as transcrições da versão atual são mantidas em memória no processo da aplicação, uma reinicialização ou perda do processo pode fazer com que o estado da transcrição deixe de existir. Portanto, o processamento OCR pesado e o armazenamento em memória são atualmente os principais pontos de fragilidade da solução em produção.

Uma versão preparada para produção deveria utilizar uma fila de processamento apropriada e armazenamento persistente, além de uma infraestrutura com recursos computacionais mais adequados para OCR.

## 7. Onde não confio 100% na solução?

A principal área em que não considero a solução totalmente confiável é o processamento de documentos com layouts semelhantes aos suportados, mas que apresentam pequenas diferenças estruturais.

Uma alteração aparentemente simples, como a mudança de uma palavra ou expressão utilizada como indicador, pode fazer com que o documento deixe de ser identificado corretamente caso o novo padrão ainda não esteja presente nos mapeamentos utilizados pela aplicação.

Também existe uma dependência das posições dos dados em determinados layouts processados por OCR. Quando uma informação é deslocada para fora da região utilizada pelo recorte do OCR, ela pode deixar de ser reconhecida mesmo que continue visualmente presente no documento.

Por esse motivo, considero a solução confiável para os layouts que foram analisados e mapeados durante o desenvolvimento, mas não garantiria o mesmo comportamento para novos documentos com pequenas variações de estrutura sem antes realizar novos testes e, possivelmente, adicionar regras específicas.
