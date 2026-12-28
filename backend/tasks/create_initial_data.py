from maintenance.models import TypePlanMaintenance
from donnees.models import TypeDocument
from utilisateur.models import Utilisateur, Role, Permission, RolePermission, Module
from . import perms_data

def create_initial_data():
    # Création des rôles par défaut
    roles = ['Responsable GMAO', 'Technicien prod', 'Technicien maintenance', 'Magasinier', 'Opérateur prod']
    for role_name in roles:
        role, _ = Role.objects.get_or_create(nomRole=role_name)
        if not role.estDefaut:
            role.estDefaut = True
            role.save()

    # Création des types de plans de maintenance par défaut
    types_plan_maintenance = ['Systematic preventive', 'Condition-based preventive', 'Corrective']
    for type_name in types_plan_maintenance:
        TypePlanMaintenance.objects.get_or_create(libelle=type_name)

    # Création des types de documents par défaut
    types_document = [
        "User manual",
        "Maintenance manual",
        "Technical datasheet",
        "Technical diagram",
        "Maintenance contract",
        "Warranty",
        "Maintenance procedure",
        "Safety instruction",
        "Intervention report",
        "Inspection report",
        "Certificate of conformity",
        "Quote / Invoice"
    ]
    for doc_type in types_document:
        TypeDocument.objects.get_or_create(nomTypeDocument=doc_type)

    # Création des modules
    modules_data = {
        'di': 'Intervention Requests',
        'bt': 'Work Orders',
        'eq': 'Equipment',
        'cp': 'Counters',
        'mp': 'Preventive Maintenance',
        'stock': 'Stock',
        'cons': 'Consumables',
        'mag': 'Warehouses',
        'user': 'Users',
        'role': 'Roles',
        'loc': 'Locations',
        'sup': 'Suppliers',
        'man': 'Manufacturers',
        'eqmod': 'Equipment Models',
        'sh': 'SRMS-MATE Intelligence',
        'export': 'Export',
        'menu': 'Menu',
        'dash': 'Dashboard',
    }
    modules = {}
    for code, nom in modules_data.items():
        module, _ = Module.objects.get_or_create(code=code, defaults={'nom': nom})
        modules[code] = module

    # Premier passage : créer/mettre à jour sans parent
    for perm_name, (description, perm_type, _parent) in perms_data.perms.items():
        module_code = perm_name.split(':')[0]
        module = modules.get(module_code)

        perm, _created = Permission.objects.get_or_create(nomPermission=perm_name)

        changed = False
        if perm.description != description:
            perm.description = description
            changed = True
        if perm.type != perm_type:
            perm.type = perm_type
            changed = True
        if module and perm.module != module:
            perm.module = module
            changed = True
        if changed:
            perm.save()

    # Deuxième passage : assigner ou effacer les parents
    for perm_name, (_description, _perm_type, parent_name) in perms_data.perms.items():
        perm = Permission.objects.get(nomPermission=perm_name)
        if parent_name:
            parent = Permission.objects.get(nomPermission=parent_name)
            if perm.parent != parent:
                perm.parent = parent
                perm.save()
        elif perm.parent is not None:
            perm.parent = None
            perm.save()

    # Assignation des permissions aux rôles
    for role_name, perm_list in perms_data.perms_map.items():
        role = Role.objects.get(nomRole=role_name)
        for perm_name in perm_list:
            perm = Permission.objects.get(nomPermission=perm_name)
            RolePermission.objects.get_or_create(role=role, permission=perm)

    # Création de l'utilisateur responsable APRÈS les permissions
    Utilisateur.objects.get_or_create(
        nomUtilisateur="responsable",
        defaults={"role": Role.objects.get(nomRole="Responsable GMAO")}
    )