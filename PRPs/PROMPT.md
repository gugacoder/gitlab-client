# Objetivo

Implementar uma cliente python Gitlab completo com todas as funcionalidades possíveis da sua API REST

# Contexto

A atual biblioteca python têm muitas limitações.
Em geral, acessar a interface REST via HTTP é mais promissor.
Por causa disso essa lib foi idealizada, para encapsular todas as funcionalidades do GitLab em um wrapper HTTP.

Um esboço da biblioteca já existe em PRPs/exemplos/gitlab_client.py
Essa é a classe que já usamos em nossos sistemas.

# Instruções

- Implementar a bibilioteca python em ./gitlab/gitlab_client.py
- Usando os principios de engenharia de softwares, SOLID, DRY, KISS, PRAGMATIC PROGRAMMER, CLEAN CODE, entre os damais
- Contemplando todas as funcionalides ou pelo menos a maior parte delas
- Em uma interface de classe organizada, limpa e intuitiva

# TDD - Test Driven Development

- Use abordagem TDD para este projeto, para garantir máxima qualidade
- Crie testes primeiro e construa a API em cima.
- Os testes podem ser em cima da interface da classe e de funcoes criticas do sistema
- O arquivo PRPs/exemplos/credencias.txt contém credenciais do Gitlab que podem ser usadas nos testes

# Pequisa

- Faça uma extensa pesquisa sobre a interface REST v4 do Gitlab para garantir máxima compatibilidade

# Notas

- **Não faça mais do que foi pedido**
- **Não crie modos no app que não foram pedidos**
- O foco é uma biblioteca completa para Gitlab construída segundo o processo TDD
- A biblioteca é focada em falantes de inglês, porntanto, embora eu esteja escrevendo em pt-BR emita artefatos em en-US

## Documentação do Gitlab v4

- [Gitlab Docs](https://docs.gitlab.com/api/rest/)

---

***COMO ESTA ESPECIFICAÇÃO PODE FICAR GRANDE, CONSIDERE QUEBRÁ-LA EM MAIS DE UM PRP NOMEADOS EM ORDEM DE EXECUÇÃO SUGERIDA***