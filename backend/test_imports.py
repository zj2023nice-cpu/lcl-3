import sys
import traceback

sys.path.insert(0, '.')

modules = [
    ('app.core.config', 'Settings'),
    ('app.core.database', 'Base'),
    ('app.core.security', 'create_access_token'),
    ('app.models', 'User'),
    ('app.models.user', 'RoleEnum'),
    ('app.models.brewery', 'Brewery'),
    ('app.models.recipe', 'Recipe'),
    ('app.models.batch', 'Batch'),
    ('app.models.inventory', 'InventoryItem'),
    ('app.models.tasting', 'TastingNote'),
    ('app.models.audit', 'AuditLog'),
    ('app.models.login_attempt', 'LoginAttempt'),
    ('app.schemas.auth', 'LoginRequest'),
    ('app.schemas.recipe', 'RecipeCreate'),
    ('app.schemas.batch', 'BatchCreate'),
    ('app.schemas.inventory', 'InventoryItemCreate'),
    ('app.schemas.tasting', 'TastingNoteCreate'),
    ('app.schemas.brewery', 'BreweryCreate'),
    ('app.services.auth_service', 'AuthService'),
    ('app.services.recipe_calculator', 'calculate_recipe'),
    ('app.services.batch_service', 'create_batch'),
    ('app.services.inventory_service', 'create_item'),
    ('app.core.deps', 'get_current_user'),
    ('app.utils.password_validator', 'validate_password'),
    ('app.utils.file_upload', 'save_upload_file'),
    ('app.utils.beerxml', 'export_recipe_to_beerxml'),
    ('app.api.auth', 'router'),
    ('app.api.users', 'router'),
    ('app.api.breweries', 'router'),
    ('app.api.recipes', 'router'),
    ('app.api.batches', 'router'),
    ('app.api.inventory', 'router'),
    ('app.api.tasting', 'router'),
    ('app.api.dashboard', 'router'),
    ('app.main', 'app'),
]

passed = 0
failed = 0

for mod_path, cls_name in modules:
    try:
        mod = __import__(mod_path, fromlist=[cls_name])
        obj = getattr(mod, cls_name)
        print(f'  OK  {mod_path}.{cls_name}')
        passed += 1
    except Exception as e:
        print(f'FAIL  {mod_path}.{cls_name}')
        traceback.print_exc()
        print()
        failed += 1

print(f'\n{passed} passed, {failed} failed')
