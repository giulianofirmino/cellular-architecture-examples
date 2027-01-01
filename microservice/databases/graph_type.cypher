MATCH (eu:Customer {id: $customer})-[:WATCHED]->(f:Movie)<-[:WATCHED]-(other:Customer),
      (other)-[:WATCHED]->(suggestion:Movie)
WHERE NOT (eu)-[:WATCHED]->(suggestion)
RETURN suggestion.title AS movie, COUNT(DISTINCT other) AS in_common
ORDER BY in_common DESC
LIMIT 5;
