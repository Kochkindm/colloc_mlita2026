def clear_flag(flag):
    # requires flag == True or flag == False
    # ensures result == False
    while flag == True:
        # invariant flag == True or flag == False
        flag = False
    return flag
