# SOLUCAO

# 1. Visão geral

O Quick Filler é uma aplicação web para extração e revisão de dados presentes em documentos PDF de folha de pagamento (payroll) e cartão de ponto (time-card), permitindo também a exportação dos resultados em JSON, CSV e XLSX.

O fluxo principal da aplicação é:

**PDF → identificação → extração → revisão → exportação**

O usuário envia o PDF pela página web e seleciona o tipo de documento solicitado pelo desafio. Apesar disso, a aplicação possui um processo próprio de identificação automática, implementado no módulo `identificador.py`, que analisa o documento e determina se ele corresponde a um `PAYROLL` ou `TIME-CARD`. A seleção manual do tipo foi mantida na interface para atender ao contrato do desafio.

Após a identificação, o documento é direcionado para o módulo correspondente: `payroll.py` ou `time-card.py`. Cada módulo possui estratégias específicas de extração de acordo com a estrutura esperada para aquele tipo de documento.

A extração tenta inicialmente utilizar a camada de texto do PDF. Quando essa abordagem não fornece informações suficientes, é utilizado OCR com Tesseract como mecanismo de fallback. Esse processo permite trabalhar tanto com PDFs que possuem texto selecionável quanto com documentos digitalizados ou que exigem reconhecimento óptico de caracteres.

No caso de payroll, o processamento busca extrair os campos (`fields`) e, quando o layout permite, as bases (`bases`). No caso de time-card, são extraídas as datas e as respectivas batidas de entrada e saída.

Ao final do processamento, os dados são organizados em uma estrutura JSON seguindo o formato definido pelo desafio e enviados para a aplicação web. O JavaScript utiliza essa estrutura para montar a tabela de resultados, permitindo que o usuário visualize e revise os dados extraídos, faça alterações quando necessário e salve a versão revisada.

Após a revisão, os dados podem ser exportados nos formatos JSON, CSV e XLSX.

## 2. Stack utilizada

Python
Django
PyMuPDF
Tesseract + português
pytesseract
OpenPyXL
HTML/CSS/JavaScript
Docker
Render

## 3. Arquitetura e fluxo

### Recebimento do documento

O endpoint de criação recebe uma requisição `POST` contendo o PDF enviado pelo usuário e o tipo de documento selecionado na interface. A view realiza as validações iniciais do arquivo, cria um identificador para a transcrição e inicia o processamento do documento.

O arquivo é então encaminhado para o processo de identificação automática, que determina se o documento corresponde a `PAYROLL` ou `TIME-CARD`.

### Processamento assíncrono

O processamento é executado em uma thread separada no backend. Dessa forma, a requisição inicial pode retornar rapidamente com o identificador da transcrição enquanto o processamento do PDF continua em segundo plano.

No frontend, o JavaScript utiliza `fetch` para consultar periodicamente o estado da transcrição. Enquanto o processamento está em andamento, a interface informa que o documento está sendo processado. Quando o backend retorna o estado de conclusão, os dados são carregados e apresentados na página.

### Fluxo de Payroll e Time Card

Os dois tipos de documento compartilham a mesma entrada e saída da aplicação: ambos são recebidos pela mesma API, passam pelo processo de identificação e posteriormente retornam para a mesma interface web e para os mecanismos de exportação.

Entretanto, o processamento específico é separado por tipo de documento. Após a identificação, os arquivos `PAYROLL` são processados pelo módulo `payroll.py`, enquanto os arquivos `TIME-CARD` são processados pelo módulo `time-card.py`. Cada módulo possui regras e estratégias de extração próprias para lidar com as diferentes estruturas dos documentos.

### Revisão dos dados

Após a extração, a estrutura JSON resultante é enviada para o frontend, onde o JavaScript monta a tabela de dados extraídos.

O usuário pode editar os valores diretamente na interface. Ao salvar as alterações, o frontend envia a versão revisada para a API através de uma requisição `PUT`, e o backend substitui a versão anterior da transcrição pela nova estrutura recebida.

Atualmente, os resultados são mantidos em memória no backend, por meio da estrutura utilizada para armazenar as transcrições.

### Geração dos arquivos

As exportações utilizam a versão atual dos dados armazenada no backend, incluindo eventuais alterações realizadas pelo usuário durante a revisão.

O JSON é gerado diretamente a partir da estrutura de dados da transcrição. O CSV é construído a partir dos campos extraídos e, no caso de payroll, também das bases identificadas.

A geração do XLSX possui um processamento adicional utilizando `openpyxl`, pois a planilha recebe uma estrutura própria de colunas, cabeçalhos, dimensionamento e formatação visual. Também são aplicados destaques para situações identificadas durante a extração, como páginas vazias, valores contendo incertezas e inconsistências na sequência de datas ou competências.

## 4. Extração de documentos

### Cartão de ponto

A extração dos cartões de ponto começa com o texto obtido diretamente do PDF ou, quando necessário, pelo OCR. Após essa etapa, o conteúdo passa por regras baseadas em expressões regulares (`regular expressions`) para localizar padrões conhecidos de datas e horários.

Além das expressões regulares, os extratores possuem regras específicas de acordo com o layout de cada documento. Dependendo do caso, um valor pode ser identificado pela posição em relação a um marcador, pelo conteúdo anterior ou posterior ao identificador ou pela posição relativa de um valor na mesma linha.

Essa abordagem foi utilizada porque os documentos de exemplo não possuem exatamente a mesma estrutura. Portanto, cada extrator possui regras específicas para os layouts que consegue interpretar, em vez de depender de uma única regra genérica para todos os documentos.

Os valores de data e horário identificados são preservados na estrutura de saída nos campos definidos pelo contrato do desafio, como `date_raw` para a data original e `time_hhmm` para os horários reconhecidos.

Para as batidas, o extrator mantém a ordem em que os horários foram encontrados no documento. Essa ordem é utilizada na estrutura final para representar as batidas de entrada e saída. Assim, a primeira batida é considerada uma entrada, a segunda uma saída, e assim sucessivamente.

### Holerite

A extração de holerites segue uma abordagem semelhante à utilizada nos cartões de ponto, combinando expressões regulares com regras específicas baseadas na estrutura e na posição dos dados no documento.

Os `fields` são identificados a partir de marcadores e padrões conhecidos. Após localizar um identificador, o extrator utiliza as informações relacionadas a ele, considerando sua posição e os valores próximos, para determinar descrição, referência e valor.

As `bases` possuem uma estratégia adicional baseada em mapeamentos. Foram definidos identificadores conhecidos para os diferentes tipos de bases que podem aparecer nos documentos. O resultado da extração é comparado com esses mapeamentos e, quando um identificador correspondente é encontrado, o item é classificado como uma base e armazenado separadamente na estrutura `bases` do JSON.

Essa separação permite que `fields` e `bases` sejam tratados de forma independente durante a exibição e durante a geração dos arquivos de exportação.

### Geração da matriz do XLSX

A matriz do XLSX é construída dinamicamente na view de exportação utilizando `openpyxl`. Primeiro são identificados os diferentes campos e bases presentes nas páginas processadas para determinar as colunas necessárias.

Em seguida, cada página da transcrição é convertida em uma linha da planilha, preenchendo as colunas correspondentes aos campos e às bases encontradas.

Além dos dados, a view também aplica a formatação da planilha, incluindo cabeçalhos, largura das colunas e destaques visuais para situações que exigem atenção durante a revisão.

## 5. OCR

### Por que Tesseract foi escolhido

O Tesseract foi escolhido principalmente por ser uma solução gratuita e de código aberto, além de eu já possuir experiência anterior utilizando a ferramenta em projetos de portfólio.

A utilização local também evita a dependência de serviços externos de OCR e permite que o processamento seja executado dentro do ambiente Docker da aplicação.

### Identificação e processamento de PDFs sem camada de texto

A aplicação utiliza indicadores primários e secundários para auxiliar na identificação dos tipos de documento. Esses indicadores são palavras ou expressões características dos documentos de `PAYROLL` e `TIME-CARD`.

Após a identificação, o sistema tenta inicialmente extrair o conteúdo utilizando a camada textual do PDF. Quando essa extração não fornece informações suficientes, o OCR é utilizado como alternativa.

Para o OCR, também são aplicados recortes em regiões relevantes do documento quando o layout permite. Essa estratégia reduz informações desnecessárias e ruídos presentes na página, concentrando o reconhecimento na área onde os dados relevantes estão localizados.

### Fallback

O fallback é a estratégia utilizada quando a primeira tentativa de processamento não produz um resultado suficiente.

Neste projeto, o fluxo principal é:

**Extração por PDF → verificação do resultado → OCR como fallback**

Dessa forma, documentos que possuem uma camada de texto aproveitável podem ser processados diretamente, enquanto documentos digitalizados ou com extração textual insuficiente podem utilizar OCR.

### Cobertura dos layouts testados

A cobertura obtida durante os testes foi diferente entre os documentos de exemplo.

**Payroll 01:** o documento é processado, mas nem todos os dados necessários são identificados. Os campos principais podem ser extraídos, porém as `bases` não são identificadas completamente. Um OCR mais específico para esse layout poderia aumentar a cobertura.

**Payroll 02:** processamento completo utilizando a extração de texto do PDF.

**Payroll 03:** processamento completo utilizando a extração de texto do PDF.

**Payroll 04:** os `fields` são extraídos utilizando OCR e são disponibilizados normalmente na interface e nos arquivos de exportação. Entretanto, as `bases` não são identificadas completamente. Assim como no Payroll 01, uma estratégia de OCR mais específica poderia aumentar a cobertura.

**Time Card 01:** processamento completo utilizando a extração de texto do PDF.

**Time Card 02:** processamento completo utilizando OCR. O layout possui uma estrutura mais simples, o que facilitou a identificação das datas e batidas.

**Time Card 03:** não foi implementado um extrator robusto para esse layout. Os dados aparecem em sequência sem uma estrutura de agrupamento suficientemente consistente para as regras utilizadas pelos demais documentos. Um tratamento específico seria necessário para identificar corretamente a relação entre os valores.

**Time Card 04:** foi o caso mais complexo entre os documentos avaliados. Mesmo utilizando extração textual, OCR e diferentes tentativas de processamento da imagem, não foi possível obter uma extração confiável. Esse caso exigiria uma investigação específica do layout e testes adicionais para desenvolver uma solução robusta.

Uma possibilidade futura seria utilizar técnicas de detecção de objetos, como treinamento de um modelo YOLOv8 específico para esse tipo de documento, porém essa abordagem aumentaria significativamente a complexidade do projeto e não foi adotada dentro do prazo do desafio.

## 6. Tratamento de incerteza

A aplicação não utiliza uma pontuação de confiança do OCR. Em vez disso, a confiabilidade dos dados é tratada por meio de regras de validação, padrões esperados e verificações específicas durante a extração e a geração dos resultados.

Durante a extração, as expressões regulares são utilizadas para verificar se os valores encontrados correspondem aos formatos esperados. Quando um conteúdo não corresponde ao padrão necessário, ele pode ser descartado para evitar que informações claramente inválidas sejam incluídas no resultado.

Em um dos layouts de payroll, foram identificadas inconsistências recorrentes nos valores extraídos. Para esse caso, foi criado um mapeamento contendo os valores incorretos conhecidos e suas respectivas correções. O extrator compara os valores encontrados com esse mapeamento e realiza a substituição antes de montar a estrutura JSON.

Também existem verificações durante a geração dos resultados. A aplicação identifica situações como páginas sem dados, batidas em quantidade ímpar e datas ou competências fora da sequência esperada.

### Avisos na interface

As situações que exigem atenção são apresentadas na própria página web por meio de mensagens de aviso, permitindo que o usuário revise os dados antes da exportação.

Na geração do XLSX, essas mesmas situações também recebem destaque visual. Linhas com problemas são destacadas com cores diferentes de acordo com o tipo de inconsistência, permitindo identificar rapidamente os dados que precisam de revisão.

### Páginas vazias e inconsistências de sequência

Páginas que não possuem dados extraídos permanecem representadas na estrutura de resultados, mas sem valores preenchidos. Quando aplicável, a interface apresenta um aviso para indicar que aquela página deve ser revisada.

No caso dos cartões de ponto, uma quantidade ímpar de batidas é sinalizada porque impede a formação completa de pares de entrada e saída.

Também são verificadas as sequências de datas dos cartões de ponto e as competências dos holerites. Quando uma data ou competência legível não segue a sequência esperada, a linha correspondente recebe um aviso na interface e um destaque visual na planilha XLSX.

Dessa forma, o sistema não tenta ocultar inconsistências encontradas durante a extração. Em vez disso, preserva o resultado disponível e sinaliza ao usuário os pontos que precisam de revisão.

## 7. Segurança e privacidade

### Validação do arquivo

A API realiza algumas validações antes de iniciar o processamento do documento.

O arquivo precisa possuir extensão `.pdf` e possui um limite máximo de 10 MB. Além disso, a aplicação verifica a assinatura inicial do arquivo, esperando os bytes correspondentes a `%PDF-`, e tenta abrir o documento utilizando PyMuPDF. Caso o arquivo não possa ser aberto ou não possua uma estrutura válida de PDF, a API rejeita o envio.

O limite de tamanho foi definido para evitar o processamento de arquivos excessivamente grandes dentro do contexto do desafio e reduzir o impacto de uploads que poderiam consumir muitos recursos durante o processamento.

### Proteção contra arquivos inválidos

Além da validação da extensão, a aplicação verifica a assinatura do arquivo e tenta realizar sua abertura antes de iniciar a transcrição.

Caso o PDF esteja corrompido ou não possa ser interpretado corretamente, o processamento é interrompido e a API retorna uma mensagem informando que o arquivo não pode ser lido.

### Logs e informações sensíveis

Durante o desenvolvimento foram utilizados `prints` para acompanhar o processamento e investigar problemas de extração. Antes da versão final, esses logs de depuração foram removidos dos módulos da aplicação.

A versão entregue não depende desses `prints` para seu funcionamento e evita manter no código final as informações utilizadas exclusivamente durante o processo de desenvolvimento e debugging.

### Retenção dos dados

A aplicação utiliza uma estrutura em memória no backend para armazenar as transcrições durante o funcionamento do processo.

Não existe, na versão entregue, um banco de dados persistente dedicado ao armazenamento das transcrições. Dessa forma, os dados permanecem disponíveis enquanto estiverem armazenados no processo da aplicação e podem ser perdidos caso o processo seja reiniciado.

Essa abordagem foi escolhida pela simplicidade e pelo prazo do desafio, mas não seria a estratégia adequada para uma aplicação de produção que necessitasse de persistência e histórico das transcrições.

### Limitações do armazenamento em memória

O armazenamento em memória simplifica a implementação e foi suficiente para o escopo do desafio, mas possui limitações importantes.

Como os resultados ficam associados ao processo em execução, uma reinicialização da aplicação pode remover as transcrições armazenadas. Além disso, essa abordagem não é adequada para cenários com múltiplas instâncias do servidor, pois diferentes processos não compartilhariam automaticamente o mesmo estado.

Para uma evolução do projeto, seria mais apropriado utilizar uma camada persistente, como um banco de dados, para armazenar as transcrições e seus respectivos estados de processamento.

## 8. Deploy

### Docker

O projeto possui um `<span>Dockerfile</span>` com uma configuração simples para reproduzir o ambiente necessário para execução da aplicação.

A imagem utiliza Python 3.12, instala as dependências do sistema necessárias para o OCR, incluindo o Tesseract e o pacote de idioma português, instala as dependências Python presentes no `<span>requirements.txt</span>` e executa a aplicação Django.

A configuração foi mantida propositalmente simples, priorizando a facilidade de execução e reprodução do ambiente utilizado no desenvolvimento.

### Docker Compose

Também foi disponibilizado um `<span>docker-compose.yml</span>` com uma configuração mínima para executar a aplicação e expor a porta utilizada pelo servidor Django.

O Compose não adiciona serviços externos ou uma infraestrutura adicional, pois a versão entregue não depende de banco de dados ou outros serviços para funcionar dentro do escopo do desafio.

### Deploy público

O deploy público foi realizado no Render, plataforma com a qual eu já possuía maior familiaridade e que disponibiliza uma opção gratuita adequada para disponibilizar a aplicação para avaliação.

A aplicação está disponível publicamente em:

[**https://teste-quickfiller.onrender.com**](https://teste-quickfiller.onrender.com)

### Desempenho do OCR no ambiente gratuito

Durante os testes, foi observada uma diferença significativa entre o desempenho do OCR no ambiente local e no ambiente gratuito utilizado no Render.

Em um teste com um PDF de uma página, o processamento levou aproximadamente **9 segundos no ambiente local** e aproximadamente  **9 minutos no Render Free** , uma diferença de aproximadamente **60 vezes** no tempo observado.

Esse resultado indica que o processamento de OCR é fortemente afetado pelos recursos computacionais disponíveis no ambiente gratuito.

Apesar do tempo elevado, o processamento foi concluído corretamente no ambiente público e os resultados puderam ser visualizados e exportados normalmente.

Para testes de desenvolvimento e avaliação do desempenho do OCR, recomenda-se executar a aplicação localmente, onde o processamento apresenta desempenho significativamente melhor.

## 9. Testes realizados

Durante o desenvolvimento, foram realizados testes tanto das funcionalidades principais quanto dos diferentes layouts de documentos fornecidos no desafio.

Foram testados os fluxos de envio de PDFs, identificação dos tipos de documento, extração por PDF e OCR, apresentação dos resultados na interface, edição dos dados e salvamento das alterações. Também foram testadas as exportações nos formatos JSON, CSV e XLSX, incluindo a presença das `bases` nos resultados de payroll.

Os diferentes documentos de exemplo também foram utilizados para verificar a capacidade dos extratores de lidar com estruturas distintas. Esses testes permitiram identificar quais layouts poderiam ser atendidos de forma confiável dentro do prazo e quais exigiriam estratégias específicas adicionais.

### Teste de desempenho do OCR

O teste de desempenho que mais chamou atenção foi realizado no ambiente público do Render.

Para validar se o OCR estava funcionando corretamente em produção, foi utilizado um PDF de apenas uma página. No ambiente do Render Free, o processamento levou aproximadamente **9 minutos** até que os dados fossem disponibilizados na interface.

Para comparação, o mesmo PDF foi processado no ambiente local, utilizando exatamente a mesma aplicação, e levou aproximadamente **9 segundos**.

Esse teste foi importante para separar problemas de implementação de limitações de infraestrutura. Como o processamento foi concluído corretamente em ambos os ambientes, mas apresentou uma diferença de aproximadamente 60 vezes no tempo, a principal limitação observada no deploy foi relacionada ao desempenho do ambiente gratuito utilizado para executar o OCR.

## 10. Limitações / o que ficou de fora

### OCR parcial e bases em determinados documentos

Os layouts `payroll-01` e `payroll-04` conseguem percorrer o fluxo principal da aplicação e produzir resultados utilizáveis. O OCR também apresenta resultados consistentes para os campos que consegue identificar.

A principal limitação nesses documentos está na identificação das `bases`. Para obter esses dados com maior confiabilidade, seria necessário aplicar uma estratégia de OCR mais específica, realizando o recorte da região exata onde as bases estão localizadas e utilizando regras específicas para aquele layout.

Essa estratégia foi identificada durante o desenvolvimento, mas não foi implementada dentro do prazo disponível. Dessa forma, os documentos continuam sendo processados, porém as bases podem não estar presentes no resultado final.

### Layouts não suportados completamente

Os `time-card-03` e `time-card-04` ficaram fora da cobertura completa do extrator.

No `time-card-03`, os dados aparecem em sequência, sem um agrupamento suficientemente claro que permita relacionar diretamente datas e horários utilizando as regras desenvolvidas para os demais documentos. Além da extração dos valores, seria necessário desenvolver uma etapa adicional de organização e associação dos dados.

O `time-card-04` apresentou uma dificuldade ainda maior. Foram realizadas tentativas utilizando extração textual, OCR e processamento das imagens, mas não foi encontrada uma abordagem simples e confiável dentro do prazo do desafio.

Uma possível evolução para esse tipo de documento seria utilizar técnicas de visão computacional e detecção de objetos, por exemplo treinando um modelo YOLOv8 específico para identificar regiões relevantes do cartão. Entretanto, essa solução aumentaria consideravelmente a complexidade do projeto e exigiria uma etapa adicional de pesquisa e treinamento.

### Performance no Render Free

O processamento OCR apresenta desempenho significativamente inferior no ambiente gratuito utilizado no Render quando comparado ao ambiente local.

Embora o OCR funcione corretamente no deploy público, o tempo de processamento pode ser elevado. Em um teste com um PDF de uma página, foram observados aproximadamente 9 minutos no Render contra aproximadamente 9 segundos no ambiente local.

Essa limitação está relacionada ao ambiente de execução utilizado para o deploy e não impediu o funcionamento da aplicação, mas torna o processamento OCR pouco adequado para testes rápidos ou processamento de grandes volumes nessa infraestrutura gratuita.

### Refatorações arquiteturais futuras

Uma evolução importante seria modularizar ainda mais os extratores, principalmente para os diferentes layouts de PDF.

Uma possibilidade seria separar as regras específicas de cada layout em módulos próprios, mantendo uma estrutura comum entre os extratores. Dessa forma, novos layouts poderiam ser adicionados sem aumentar excessivamente a complexidade dos módulos existentes.

Essa organização também permitiria maior reutilização de funções, melhor separação de responsabilidades e um código mais fácil de manter e expandir.

Essa refatoração não foi priorizada na versão entregue porque o objetivo principal durante o prazo do desafio foi garantir o funcionamento do fluxo completo de processamento, revisão e exportação.

## 11. Melhorias futuras

### OCR assistido

Uma evolução que ficou fora do escopo seria implementar um OCR assistido pelo usuário.

Nesse modelo, o usuário poderia selecionar diretamente na visualização do PDF a região que contém os dados que deseja extrair. A aplicação utilizaria essa região como área de interesse para o OCR, reduzindo ruídos e evitando que o reconhecimento precise analisar toda a página.

Essa abordagem foi testada em um pequeno protótipo separado do projeto e apresentou resultados promissores. Com uma implementação mais completa, combinada com a geração das planilhas, seria possível criar um fluxo como:

**seleção da região → OCR → organização dos dados → planilha**

Essa estratégia poderia ampliar significativamente a cobertura para documentos com layouts diferentes dos mapeados pelos extratores atuais.

### Parser modular

Outra melhoria seria aumentar a modularização do código, principalmente nos parsers.

As regras específicas de cada layout poderiam ser isoladas em módulos próprios, seguindo uma estrutura comum entre os diferentes tipos de documento. Isso permitiria reutilizar funções compartilhadas e adicionar novos layouts com menor impacto sobre os extratores existentes.

O resultado seria um código mais organizado, legível e fácil de manter e expandir.

### Processamento mais robusto

O processamento poderia ser evoluído para lidar melhor com documentos de maior variedade e volume.

Entre as possíveis melhorias estão estratégias de pré-processamento de imagem mais específicas para cada layout, mecanismos mais robustos de identificação das regiões relevantes e processamento OCR especializado de acordo com o tipo de documento.

Também seria possível substituir o processamento em threads dentro do processo web por uma arquitetura própria para tarefas assíncronas, permitindo maior controle sobre filas, concorrência, tempo de execução e falhas durante o processamento de documentos.

### Persistência e infraestrutura para produção

Para um ambiente de produção real, seria recomendável substituir o armazenamento atual em memória por um banco de dados, permitindo persistir as transcrições, seus estados e os resultados das revisões.

Também seria necessário utilizar uma infraestrutura com maior capacidade computacional para o processamento de OCR, especialmente para documentos com várias páginas ou processamento simultâneo de múltiplos arquivos.

Com essas mudanças, a aplicação poderia evoluir de uma solução voltada ao desafio técnico para um sistema preparado para maior volume de documentos e usuários.
