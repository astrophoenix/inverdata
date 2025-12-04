INSERT INTO core_calificacionriesgo (codigo, descripcion, creado_en, actualizado_en) VALUES
-- AAA no lleva modificadores
('AAA', 'La situación de la institución financiera es muy fuerte y tiene una sobresaliente trayectoria de rentabilidad, lo cual se refleja en una excelente reputación en el medio, muy buen acceso a sus mercados naturales de dinero y claras perspectivas de estabilidad. Si existe debilidad o vulnerabilidad en algún aspecto de las actividades de la institución, ésta se mitiga enteramente con las fortalezas de la organización.', NOW(), NOW()),
('AAA-', 'La institución financiera muestra una situación muy sólida, con excelente rentabilidad, reputación y estabilidad, aunque presenta ligeras vulnerabilidades que están plenamente compensadas por sus fortalezas. El riesgo de incumplimiento es extremadamente bajo.', NOW(), NOW()),

-- AA
('AA+', 'La institución es muy sólida financieramente, tiene buenos antecedentes de desempeño y no parece tener aspectos débiles que se destaquen. Su perfil general de riesgo, aunque bajo, no es tan favorable como el de las instituciones que se encuentran en la categoría más alta de calificación.', NOW(), NOW()),
('AA',  'La institución es muy sólida financieramente, tiene buenos antecedentes de desempeño y no parece tener aspectos débiles que se destaquen. Su perfil general de riesgo, aunque bajo, no es tan favorable como el de las instituciones que se encuentran en la categoría más alta de calificación.', NOW(), NOW()),
('AA-', 'La institución es muy sólida financieramente, tiene buenos antecedentes de desempeño y no parece tener aspectos débiles que se destaquen. Su perfil general de riesgo, aunque bajo, no es tan favorable como el de las instituciones que se encuentran en la categoría más alta de calificación.', NOW(), NOW()),

-- A
('A+', 'La institución es fuerte, tiene un sólido récord financiero y es bien recibida en sus mercados naturales de dinero. Es posible que existan algunos aspectos débiles, pero es de esperarse que cualquier desviación con respecto a los niveles históricos de desempeño de la entidad sea limitada y que se superará rápidamente. La probabilidad de que se presenten problemas significativos es muy baja, aunque de todos modos ligeramente más alta que en el caso de las instituciones con mayor calificación.', NOW(), NOW()),
('A',  'La institución es fuerte, tiene un sólido récord financiero y es bien recibida en sus mercados naturales de dinero. Es posible que existan algunos aspectos débiles, pero es de esperarse que cualquier desviación con respecto a los niveles históricos de desempeño de la entidad sea limitada y que se superará rápidamente. La probabilidad de que se presenten problemas significativos es muy baja, aunque de todos modos ligeramente más alta que en el caso de las instituciones con mayor calificación.', NOW(), NOW()),
('A-', 'La institución es fuerte, tiene un sólido récord financiero y es bien recibida en sus mercados naturales de dinero. Es posible que existan algunos aspectos débiles, pero es de esperarse que cualquier desviación con respecto a los niveles históricos de desempeño de la entidad sea limitada y que se superará rápidamente. La probabilidad de que se presenten problemas significativos es muy baja, aunque de todos modos ligeramente más alta que en el caso de las instituciones con mayor calificación.', NOW(), NOW()),

-- BBB
('BBB+', 'Se considera que claramente esta institución tiene buen crédito. Aunque son evidentes algunos obstáculos menores, éstos no son serios y/o son perfectamente manejables a corto plazo.', NOW(), NOW()),
('BBB',  'Se considera que claramente esta institución tiene buen crédito. Aunque son evidentes algunos obstáculos menores, éstos no son serios y/o son perfectamente manejables a corto plazo.', NOW(), NOW()),
('BBB-', 'Se considera que claramente esta institución tiene buen crédito. Aunque son evidentes algunos obstáculos menores, éstos no son serios y/o son perfectamente manejables a corto plazo.', NOW(), NOW()),

-- BB
('BB+', 'La institución goza de un buen crédito en el mercado, sin deficiencias serias, aunque las cifras financieras revelan por lo menos un área fundamental de preocupación que le impide obtener una calificación mayor. Es posible que la entidad haya experimentado un período de dificultades recientemente, pero no se espera que esas presiones perduren a largo plazo. La capacidad de la institución para afrontar imprevistos, sin embargo, es menor que la de organizaciones con mejores antecedentes operativos.', NOW(), NOW()),
('BB',  'La institución goza de un buen crédito en el mercado, sin deficiencias serias, aunque las cifras financieras revelan por lo menos un área fundamental de preocupación que le impide obtener una calificación mayor. Es posible que la entidad haya experimentado un período de dificultades recientemente, pero no se espera que esas presiones perduren a largo plazo. La capacidad de la institución para afrontar imprevistos, sin embargo, es menor que la de organizaciones con mejores antecedentes operativos.', NOW(), NOW()),
('BB-', 'La institución goza de un buen crédito en el mercado, sin deficiencias serias, aunque las cifras financieras revelan por lo menos un área fundamental de preocupación que le impide obtener una calificación mayor. Es posible que la entidad haya experimentado un período de dificultades recientemente, pero no se espera que esas presiones perduren a largo plazo. La capacidad de la institución para afrontar imprevistos, sin embargo, es menor que la de organizaciones con mejores antecedentes operativos.', NOW(), NOW()),

-- B
('B+', 'Aunque esta escala todavía se considera como crédito aceptable, la institución tiene algunas deficiencias significativas. Su capacidad para manejar un mayor deterioro está por debajo de las instituciones con mejor calificación.', NOW(), NOW()),
('B',  'Aunque esta escala todavía se considera como crédito aceptable, la institución tiene algunas deficiencias significativas. Su capacidad para manejar un mayor deterioro está por debajo de las instituciones con mejor calificación.', NOW(), NOW()),
('B-', 'Aunque esta escala todavía se considera como crédito aceptable, la institución tiene algunas deficiencias significativas. Su capacidad para manejar un mayor deterioro está por debajo de las instituciones con mejor calificación.', NOW(), NOW()),

-- C
('C', 'Las cifras financieras de la institución sugieren obvias deficiencias, muy probablemente relacionadas con la calidad de los activos y/o de una mala estructuración del balance. Hacia el futuro existe un considerable nivel de incertidumbre. Es dudosa su capacidad para soportar problemas inesperados adicionales.', NOW(), NOW()),

-- D
('D', 'La institución tiene considerables deficiencias que probablemente incluyen dificultades de fondeo o de liquidez. Existe un alto nivel de incertidumbre sobre si esta institución podrá afrontar problemas adicionales.', NOW(), NOW()),

-- E
('E', 'La institución afronta problemas muy serios y por lo tanto existe duda sobre si podrá continuar siendo viable sin alguna forma de ayuda externa, o de otra naturaleza.', NOW(), NOW());



INSERT INTO core_calificacionriesgo (codigo, descripcion, creado_en, actualizado_en) VALUES
('AAA-', 'La institución financiera muestra una situación muy sólida, con excelente rentabilidad, reputación y estabilidad, aunque presenta ligeras vulnerabilidades que están plenamente compensadas por sus fortalezas. El riesgo de incumplimiento es extremadamente bajo.', NOW(), NOW());