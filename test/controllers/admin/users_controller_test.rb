require 'test_helper'

class Admin::UsersControllerTest < ActionDispatch::IntegrationTest
  setup do
    @admin = create_user(role: User::ADMIN)
    @staff = create_user
    sign_in @admin
  end

  test 'changes role and access with the buttons on the page' do
    get admin_users_path
    assert_select "form[action='#{admin_user_path(@staff)}'] input[name='user[role]'][value=admin]"
    assert_select "form[action='#{admin_user_path(@admin)}']", 0

    patch admin_user_path(@staff), params: { user: { role: 'admin' } }
    assert @staff.reload.admin?
    patch admin_user_path(@staff), params: { user: { active: false } }
    assert_not @staff.reload.active?
  end

  test 'admins cannot lock themselves out' do
    patch admin_user_path(@admin), params: { user: { role: 'staff', active: false } }
    assert @admin.reload.admin? && @admin.active?
  end

  test 'only role and access can be changed' do
    patch admin_user_path(@staff), params: { user: { role: 'owner', email: 'other@example.com' } }
    assert_equal User::STAFF, @staff.reload.role
    assert_not_equal 'other@example.com', @staff.email
  end

  test 'staff cannot promote themselves' do
    sign_in @staff
    patch admin_user_path(@staff), params: { user: { role: 'admin' } }
    assert_not @staff.reload.admin?
  end
end
