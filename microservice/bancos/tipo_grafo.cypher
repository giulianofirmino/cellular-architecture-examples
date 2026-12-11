// Grafo no Neo4j: quem assistiu ao mesmo filme também assistiu
MATCH (eu:Cliente {id: $cliente})-[:ASSISTIU]->(f:Filme)<-[:ASSISTIU]-(outro:Cliente),
      (outro)-[:ASSISTIU]->(sugestao:Filme)
WHERE NOT (eu)-[:ASSISTIU]->(sugestao)                 // só o que eu ainda não vi
RETURN sugestao.titulo AS filme, COUNT(DISTINCT outro) AS em_comum
ORDER BY em_comum DESC
LIMIT 5;
