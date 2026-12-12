SELECT key,topic FROM traffic WHERE lane=:lane AND subscriber IS NULL ORDER BY seq
