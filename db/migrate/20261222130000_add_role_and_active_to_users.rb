class AddRoleAndActiveToUsers < ActiveRecord::Migration[6.0]
  def change
    add_column :users, :role, :string, null: false, default: 'staff'
    add_column :users, :active, :boolean, null: false, default: true
  end
end
