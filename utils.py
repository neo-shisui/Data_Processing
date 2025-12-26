def make_disjoint_groups(lists):
    # convert to sets, remove empty lists
    groups = [set(lst) for lst in lists if lst]

    merged = True
    while merged:
        merged = False
        new_groups = []
        used = [False] * len(groups)

        for i in range(len(groups)):
            if used[i]:
                continue

            current = set(groups[i])
            used[i] = True

            for j in range(i + 1, len(groups)):
                if used[j]:
                    continue

                # 🔑 overlap → merge
                if current & groups[j]:
                    current |= groups[j]
                    used[j] = True
                    merged = True

            new_groups.append(current)

        groups = new_groups

    return [sorted(g) for g in groups]
