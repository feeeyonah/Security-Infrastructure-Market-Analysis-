import categorisation_algorithms

CATEGORY = 'dspm' # The category which we want the thesis to answer

def main():
    # Must contain key DSPM concepts (assuming these are now single phrases)
    searches = required_terms = [
        'data security',
        'security posture',
        'data posture',
        'data security posture management',
        'security management',
        'dspm'
    ]

    categorisation_algorithms.search(searches, required_terms, CATEGORY)

if __name__ == '__main__':
    main()