def string_contains_all(target_string, string_list: list):
    if not isinstance(string_list, list):
        raise Exception("Argument should be a list")
    for string in string_list:
        if string not in target_string:
            print(f"String \n \"{string}\" \nnot found in \n \"{target_string}\" ")
            return False
    return True


def string_not_contains_all(target_string, string_list: list):
    if not isinstance(string_list, list):
        raise Exception("Argument should be a list")
    for string in string_list:
        if string in target_string:
            print(f"String \n \"{string}\" \n found in \n \"{target_string}\" ")
            return False
    return True
